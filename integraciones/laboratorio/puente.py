"""Canal de entrega de copias y lectura de estado. No importa la aplicación de misión."""

import json
import os
import subprocess
import sys
import time

from integraciones import conectores
from integraciones.yamcs import servidor
from socl.paquete import PACKET_SIZE, decode_tm

from . import identidad
from .linux import BASE, DISTRO, paths
from .recibir import seal, verify

READER = ["wsl.exe", "-d", DISTRO, "-u", "socl-export", "--cd", "/", "--exec"]
SCENARIO = "etapa4"
BLOCK = 256
ISSUES = (OSError, ValueError, KeyError, TypeError, RuntimeError, subprocess.SubprocessError)
STATUS = BASE / "estado.json"
CURSOR = BASE / "entregas.json"


def read_status():
    out = subprocess.check_output(
        [*READER, "cat", "/run/socl-monitor/estado.json"], timeout=5, stderr=subprocess.DEVNULL
    )
    data = json.loads(out)
    if not -5 <= time.time() - data["checked_at"] / 1000 < 40:
        raise ValueError("Diagnóstico vencido.")
    return data


def transport(doc, *, identity=False):
    key = conectores._read(BASE / "canal.key", 32)
    command = [*READER, "python3", "-I", "-B", "/opt/socl/recibir.py"]
    if identity:
        command.append("--identidad")
    reply = subprocess.run(
        command,
        input=seal(key, doc, b"identidad" if identity else b"entrada"),
        capture_output=True,
        timeout=8,
        check=True,
    )
    result = verify(key, reply.stdout, b"acuse-identidad" if identity else b"acuse")
    if result["serial"] != doc["serial"]:
        raise ValueError("Respuesta de otra entrega.")
    return result


def events(folder, origin, cursor):
    pending = []
    for name in ("wazuh.1.jsonl", "wazuh.jsonl"):
        path = folder / name
        if not path.exists():
            continue
        for line in conectores._read(path, 5 * conectores.MIB).splitlines():
            row = json.loads(line)
            if row["archive_id"] != origin:
                raise ValueError("No mezclar series de eventos.")
            if row["seq"] > cursor:
                pending.append(row)
                if len(pending) >= BLOCK:
                    return pending
    return pending


def engineering(folder, origin, total, last):
    """Sólo se avanza a partir de la secuencia leída del archivo de Yamcs."""
    if not 0 <= last <= total:
        raise ValueError("La historia de Yamcs no corresponde al corte de SOCL.")
    if last == total:
        return 0
    first = last // BLOCK * BLOCK + 1
    body = conectores._read(folder / f"tm-{origin}-{first:010d}.bin", BLOCK * PACKET_SIZE)
    if len(body) % PACKET_SIZE or len(body) <= (last - first + 1) * PACKET_SIZE:
        raise ValueError("Bloque incompleto.")
    tail = body[(last - first + 1) * PACKET_SIZE : (total - first + 1) * PACKET_SIZE]
    if decode_tm(tail[:PACKET_SIZE])["seq"] != last + 1:
        raise ValueError("Secuencia inesperada en la copia.")
    return servidor.entregar(tail)


class Bridge:
    def __init__(self, reader):
        self.reader = reader
        self.state = {"events": 0}
        if CURSOR.exists():
            self.state = json.loads(conectores._read(CURSOR, 8192))

    def cycle(self):
        yamcs = servidor.estado()
        status = {"yamcs": yamcs, "observed_at": int(time.time() * 1000)}
        try:
            status.update(read_status())
        except ISSUES:
            status["guest_error"] = "Falta diagnóstico de Linux"
        try:
            status["identity"] = identidad.poll(transport)
        except ISSUES:
            status["identity_error"] = "Sonda de identidad sin acuse"
        try:
            self.transfer(status)
        except ISSUES as exc:
            status["error"] = f"Entrega sin confirmar ({type(exc).__name__})"
        status["pid"] = os.getpid()
        conectores._save(STATUS, status)
        return status

    def transfer(self, status):
        reader, state = self.reader, self.state
        yamcs = status["yamcs"]
        result = reader.once()
        if result["zabbix"] != "local":
            status["error"] = "Sin muestra reciente de SOCL"
            return
        sample = json.loads(conectores._read(reader.target / "ultimo-zabbix.json", 65536))
        origin = sample["archive_id"]
        values = sample["values"]
        if state.setdefault("archive_id", origin) != origin:
            raise ValueError("No se admite cambiar el origen del laboratorio.")
        status.update(
            archive_id=origin,
            run_id=sample["run_id"],
            sample_seq=sample["sample_seq"],
            events_total=values["events_total"],
            tm_total=values["tm_total"],
            producer_at=values["heartbeat"] * 1000,
            events_missed=result["eventos_omitidos"],
        )
        # Fijar el origen antes de la primera entrega aun si se interrumpe el ciclo.
        conectores._save(CURSOR, state)
        if (
            yamcs.get("connected")
            and not yamcs.get("error")
            and values["snapshot_valid"]
            and values["integrity_ok"]
        ):
            try:
                last = yamcs["last_seq"] or 0
                if last >= state.get("awaiting", 0) or time.time() - state.get("sent", 0) > 60:
                    count = engineering(reader.source, origin, values["tm_total"], last)
                    if count:
                        state.update(awaiting=last + count, sent=time.time())
                        conectores._save(CURSOR, state)
            except ISSUES:
                yamcs["error"] = "Copia de telemetría pendiente"
        if result["wazuh"] not in ("entregado", "sin novedades"):
            status["events_error"] = "Revisar el lector de eventos"
        try:
            rows = events(reader.target, origin, state["events"])
        except ISSUES:
            rows = []
            status["events_error"] = "Error de lectura de eventos"
        receipt = transport(
            dict(
                schema="socl.delivery.v1",
                serial=time.time_ns(),
                archive_id=origin,
                metrics=sample,
                events=rows,
                yamcs=yamcs,
            )
        )
        state["events"] = receipt["events"]
        status["delivered"] = receipt
        conectores._save(CURSOR, state)


def run():
    paths()
    with conectores.consumer(SCENARIO) as reader:
        bridge = Bridge(reader)
        while not (BASE / "detener-puente").exists():
            start = time.monotonic()
            try:
                bridge.cycle()
            except ISSUES as exc:
                print(
                    "Fallo de lectura del puente", type(exc).__name__, file=sys.stderr, flush=True
                )
            time.sleep(max(0.15, 5 - (time.monotonic() - start)))


if __name__ == "__main__":
    run()
