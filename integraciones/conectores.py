"""Consumidor de observación de SOCL. No importa el motor ni el servidor de misión."""

import argparse
import json
import msvcrt
import os
import re
import sys
import time
from contextlib import contextmanager
from copy import deepcopy
from pathlib import Path
from tempfile import NamedTemporaryFile

from socl.ubicacion import en_unidad_local

from .wazuh import proyeccion as wazuh
from .zabbix import sender as zabbix

ROOT = Path(__file__).resolve().parents[1] / ".local"
MIB = 1024 * 1024
BAD_INPUT = (ValueError, OSError, KeyError, TypeError, OverflowError, RecursionError)


def _scenario(value):
    if (
        not re.fullmatch("[a-zA-Z0-9][a-zA-Z0-9_-]{0,31}", value)
        or value.lower() == "principal"
        or Path(value).is_reserved()
    ):
        raise argparse.ArgumentTypeError("Usá un escenario local de observación.")
    return value.lower()


def _safe(path):
    if (
        path.is_symlink()
        or path.is_junction()
        or (path.exists() and (not path.is_file() or path.stat().st_nlink != 1))
    ):
        raise ValueError("Archivo no regular o con enlaces.")
    return path


def _read(path, limit):
    with _safe(path).open("rb") as src:
        data = src.read(limit + 1)
    if len(data) > limit:
        raise ValueError("Archivo mayor que el contrato.")
    return data


def _encode(obj):
    return (json.dumps(obj, separators=(",", ":"), allow_nan=False) + "\n").encode()


def _save(path, obj):
    with NamedTemporaryFile(dir=path.parent, delete_on_close=False) as out:
        tmp = Path(out.name)
        out.write(_encode(obj))
        out.flush()
        os.fsync(out.fileno())
        out.close()
        tmp.replace(_safe(path))


@contextmanager
def consumer(scenario, port=None):
    """Un solo consumidor por escenario. Todas las salidas son independientes del productor."""
    name = _scenario(scenario)
    source = ROOT / "observacion" / name
    target = ROOT / "conectores" / name
    if not en_unidad_local(ROOT):
        raise ValueError("Se requiere una instalación en disco local.")
    for folder in (ROOT, source.parent, source, target.parent, target):
        if folder.is_symlink() or folder.is_junction() or folder.resolve() != folder:
            raise ValueError("Carpeta con enlaces.")
    target.mkdir(parents=True, exist_ok=True)
    with _safe(target / "lector.lock").open("a+b") as lock:
        lock.seek(0)
        msvcrt.locking(lock.fileno(), msvcrt.LK_NBLCK, 1)
        yield _Consumer(source, target, port)


class _Consumer:
    def __init__(self, source, target, port):
        self.source, self.target, self.port = source, target, port
        self.path = target / "estado.json"
        self.spool = target / "wazuh.jsonl"
        self.state = {"seq": 0, "gaps": 0}
        if _safe(self.path).exists():
            self.state = json.loads(_read(self.path, 4 * MIB))

    def _origin(self, origin):
        if self.state.setdefault("archive_id", origin) != origin:
            raise ValueError("Origen diferente del registrado.")

    def _tail(self):
        # Una interrupción entre el append y el guardado del cursor no debe repetir alertas.
        if not _safe(self.spool).exists():
            return 0
        with self.spool.open("r+b") as log:
            length = log.seek(0, os.SEEK_END)
            start = max(0, length - 4096)
            log.seek(start)
            data = log.read(4096)
            end = data.rfind(b"\n") + 1
            if not end and start:
                raise ValueError("Cola JSONL no reconocida.")
            if end < len(data):
                prefix = b'{"event_id":"'
                if not (data[end:].startswith(prefix) or prefix.startswith(data[end:])):
                    raise ValueError("Cola JSONL no reconocida.")
                log.truncate(start + end)
            if not end:
                return 0
            last = json.loads(data[:end].splitlines()[-1])
            if last["socl_stream"] != "socl.wazuh.v1" or type(last["seq"]) is not int:
                raise ValueError("Cola JSONL no reconocida.")
            self._origin(last["archive_id"])
            return last["seq"]

    def _events(self, now):
        # La fuente rota y sustituye archivos. Reabrir y comparar por secuencia.
        out = bytearray()
        written = self._tail()
        last = self.state["seq"]
        pending = {"windows": deepcopy(self.state.get("windows", {}))}
        gaps = 0
        for name in ("eventos.1.jsonl", "eventos.jsonl"):
            try:
                data = _read(self.source / name, MIB + 4096)
            except FileNotFoundError:
                if name == "eventos.1.jsonl":
                    continue
                raise
            if data and not data.endswith(b"\n"):
                raise ValueError("Línea de evento incompleta.")
            for line in data.splitlines():
                event = json.loads(line)
                if not wazuh.ID.fullmatch(event["archive_id"]):
                    raise ValueError("Origen inválido.")
                self._origin(event["archive_id"])
                if event["seq"] <= last:
                    continue
                row = wazuh.project(event, pending, now)
                gaps += event["seq"] - last - 1
                last = event["seq"]
                if last > written:
                    out.extend(_encode(row))
        if last == self.state["seq"]:
            return "sin novedades"
        wazuh.expire(pending, now)
        if _safe(self.spool).exists() and self.spool.stat().st_size + len(out) > 4 * MIB:
            self.spool.replace(_safe(self.target / "wazuh.1.jsonl"))
        if out:
            with self.spool.open("ab") as log:
                log.write(out)
                log.flush()
                os.fsync(log.fileno())
        self.state.update(pending, seq=last, gaps=self.state["gaps"] + gaps)
        _save(self.path, self.state)
        return "entregado"

    def _metrics(self, now):
        data = json.loads(_read(self.source / "metricas.json", 65536))
        observed = wazuh.instant(data)
        sample = zabbix.project(data, observed)
        self._origin(sample["archive_id"])
        if not -5 <= now - observed <= 30:
            return "sin muestra reciente"
        key = [sample["run_id"], sample["sample_seq"]]
        previous = self.state.get("sample")
        if previous != key:
            if previous and (
                (previous[0] == key[0] and previous[1] > key[1])
                or self.state["observed"] > observed
            ):
                raise ValueError("Muestra fuera de orden.")
            _save(self.target / "ultimo-zabbix.json", sample)
            self.state.update(sample=key, observed=observed)
            _save(self.path, self.state)
        if self.port is None:
            return "local"
        if self.state.get("ack") == key:
            return "confirmado"
        try:
            zabbix.send(sample, "SOCL-" + self.source.name, self.port)
        except BAD_INPUT:
            return "sin confirmación"
        self.state["ack"] = key
        _save(self.path, self.state)
        return "confirmado"

    def once(self, now=None):
        if (
            self.source.is_symlink()
            or self.source.is_junction()
            or self.source.resolve() != self.source
        ):
            raise ValueError("Directorio de observación con enlaces.")
        if self.target.resolve() != self.target:
            raise ValueError("Directorio de salida con enlaces.")
        now = time.time() if now is None else now
        result = {}
        for kind, handler in (("wazuh", self._events), ("zabbix", self._metrics)):
            try:
                result[kind] = handler(now)
            except FileNotFoundError:
                result[kind] = "sin archivo"
            except BAD_INPUT:
                result[kind] = "error de lectura, contrato o escritura"
        result["eventos_omitidos"] = self.state["gaps"]
        return result


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--escenario", required=True, type=_scenario)
    parser.add_argument("--zabbix-port", type=int, help="Puerto TCP local en 127.0.0.1")
    parser.add_argument("--una-vez", action="store_true", help="Procesar sólo el corte disponible")
    args = parser.parse_args(argv)
    if args.zabbix_port is not None and not 1 <= args.zabbix_port <= 65535:
        parser.error("Puerto fuera de rango.")
    try:
        with consumer(args.escenario, args.zabbix_port) as reader:
            previous = None
            while True:
                start = time.monotonic()
                result = reader.once()
                # No repetir avisos mientras se conserve el mismo estado de los destinos.
                if result != previous:
                    print(json.dumps(result, ensure_ascii=False), flush=True)
                    previous = result
                if args.una_vez:
                    ok = result["wazuh"] in ("entregado", "sin novedades")
                    return 0 if ok and result["zabbix"] in ("local", "confirmado") else 1
                time.sleep(max(0, 5 - (time.monotonic() - start)))
    except KeyboardInterrupt:
        return 0
    except BAD_INPUT:
        sys.exit("Revisá el bloqueo del lector, las rutas del proyecto y el estado local.")


if __name__ == "__main__":
    sys.exit(main())
