"""Corte frío del centro y verificación descartable de la frontera de distribución."""

import hmac
import json
import re
import shutil
import socket
from contextlib import closing, contextmanager

from integraciones.continuidad import paquete
from integraciones.continuidad.custodia import recover
from integraciones.yamcs.avanzado.instancia import BASE, PORT, PURPOSE
from socl.__main__ import exclusive
from socl.avanzado import respaldo as turno
from socl.avanzado.archivo import ROOT, Corrupt, Ledger, secure
from socl.ubicacion import en_unidad_local

YAMCS = BASE / "yamcs"
CICLO = re.compile(r"[a-f0-9]{12}")
SECRET = re.compile(r"secreto-([a-f0-9]{12})\.dpapi")


def _target(nombre):
    if not isinstance(nombre, str) or not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_-]{0,31}", nombre):
        raise ValueError("Usá un nombre de 1 a 32 letras o números ASCII, guion o guion bajo.")
    return paquete.named("copias", "centro7-" + nombre)


@contextmanager
def _cold():
    # No crear la estructura de una misión ausente. El único archivo que se
    # abre para bloquear el origen es el mismo instance.lock de Centro7.
    folder = turno.BASE / "operacion"
    if not secure(folder / "turno.sqlite").is_file():
        raise Corrupt("Falta el archivo del turno.")
    secure(folder / "instance.lock")
    try:
        with exclusive(folder), socket.socket() as guard:
            try:
                guard.setsockopt(socket.SOL_SOCKET, socket.SO_EXCLUSIVEADDRUSE, 1)
                guard.bind(("127.0.0.8", PORT))
            except OSError:
                raise RuntimeError(
                    "Esperá la salida de Yamcs del turno y volvé a intentar."
                ) from None
            yield
    except SystemExit:
        raise RuntimeError("Cerrá el turno antes de iniciar el respaldo en frío.") from None


def _directory(path):
    if (
        not path.is_relative_to(ROOT / ".local")
        or not en_unidad_local(path)
        or path.resolve() != path
        or not path.is_dir()
        or path.is_symlink()
        or path.is_junction()
    ):
        raise Corrupt("Directorio de Yamcs ausente o enlazado.")
    return path


def _inventory(home):
    """Enumerar sin seguir enlaces, incluso en el nivel de los ciclos."""
    _directory(home)
    files = {}

    def register(path):
        info = secure(path).stat()
        if not path.is_file() or path.is_symlink():
            raise Corrupt("Archivo de Yamcs inválido.")
        files[path.relative_to(home)] = (info.st_dev, info.st_ino, info.st_size, info.st_mtime_ns)

    register(home / "cliente.dpapi")
    keys = set()
    for path in home.iterdir():
        if match := SECRET.fullmatch(path.name):
            keys.add(match[1])
            register(path)
    data = _directory(home / "data")
    pending = [data]
    while pending:
        for path in pending.pop().iterdir():
            if path.is_dir():
                if path.parent == data and CICLO.fullmatch(path.name) and path.name not in keys:
                    raise Corrupt("Ciclo de Yamcs sin clave asociada.")
                pending.append(_directory(path))
            else:
                register(path)
    return files


def _credentials(path):
    try:
        data = json.loads(recover(secure(path).read_bytes(), PURPOSE + path.name.encode()))
    except (ValueError, OSError):
        raise Corrupt("No se pudo verificar la custodia de Yamcs con el perfil actual.") from None
    if not isinstance(data, dict):
        raise Corrupt("Custodia de Yamcs incorrecta.")
    return data


def _cursor(home, run, ledger):
    keys = _credentials(home / f"secreto-{run}.dpapi")
    channel = keys.get("channel")
    if (
        not isinstance(channel, str)
        or not re.fullmatch("[0-9a-f]{64}", channel)
        or not keys.get("server")
        or not keys.get("monitor")
    ):
        raise Corrupt("Faltan claves del ciclo de Yamcs.")
    path = secure(home / "data" / run / "canal/avance.json")
    if not path.is_file() or not 32 < path.stat().st_size <= 65536:
        raise Corrupt("Falta el cursor de Yamcs o su tamaño es incorrecto.")
    msg = path.read_bytes()
    domain = f"{run}/avance.json\n".encode()
    tag = hmac.digest(bytes.fromhex(channel), domain + msg[32:], "sha256")
    if not hmac.compare_digest(tag, msg[:32]):
        raise Corrupt("HMAC de avance de Yamcs inválido.")
    try:
        state = json.loads(msg[32:])
    except ValueError:
        raise Corrupt("Cursor de Yamcs ilegible.") from None
    count = state.get("packets") if isinstance(state, dict) else None
    if type(count) is not int or not 0 <= count <= ledger.total:
        raise Corrupt("Cursor de Yamcs incompatible con el turno.")
    # El ordinal corresponde al orden de entrega. Una TM diferida puede tener
    # una secuencia menor y una reentrega conserva la secuencia anterior.
    last = ledger.receptions(offset=count - 1, limit=1)[0] if count else {}
    for k in ("seq", "utc", "received", "wall"):
        if k not in state or (count and type(state[k]) is not int) or state[k] != last.get(k):
            raise Corrupt("El último acuse de Yamcs difiere de la entrega del turno.")
    return count


def _verify(stage):
    home = stage / "etapa7/yamcs"
    inventory = _inventory(home)
    client = _credentials(home / "cliente.dpapi")
    if (
        client.get("validation") is not False
        or client.get("client") != "yamcs-turno"
        or not client.get("key")
    ):
        raise Corrupt("El cliente no pertenece al ámbito del centro.")
    folder = stage / "etapa6/operacion"
    if not all(secure(folder / name).is_file() for name in ("turno.sqlite", "turno.key")):
        raise Corrupt("Respaldo incompleto del turno.")
    with closing(Ledger(folder)) as ledger:
        if (
            not ledger.state
            or not isinstance(ledger.run, str)
            or not CICLO.fullmatch(ledger.run)
            or ledger.state.get("run") != ledger.run
            or ledger.db.execute("PRAGMA integrity_check").fetchall() != [("ok",)]
        ):
            raise Corrupt("Registro integrado inválido.")
        packets = _cursor(home, ledger.run, ledger)
        return dict(
            kind="centro7",
            run=ledger.run,
            revision=ledger.revision,
            total=ledger.total,
            packets=packets,
            backlog=ledger.total - packets,
            ciclos=len(
                {
                    p.parts[1]
                    for p in inventory
                    if len(p.parts) > 2 and p.parts[0] == "data" and CICLO.fullmatch(p.parts[1])
                }
            ),
            ledger=True,
            cursor_hmac=True,
        )


def backup(nombre):
    """Publica un paquete integrado y devuelve sólo datos de control."""
    target = _target(nombre)
    if target.exists():
        raise FileExistsError("Ya existe ese respaldo del centro.")
    with paquete.temp() as work:
        stage = work / "archivos"
        with _cold():
            before = _inventory(YAMCS)
            files = turno._files()
            cut = turno._copy(stage)
            for relative in before:
                src = secure(YAMCS / relative)
                dest = paquete.safe(stage / "etapa7/yamcs" / relative)
                dest.parent.mkdir(exist_ok=True, parents=True)
                shutil.copyfile(src, dest)
            if before != _inventory(YAMCS) or files != turno._files():
                raise Corrupt("Los archivos cambiaron durante la copia en frío.")
        # La verificación y el cifrado sólo necesitan el corte privado.
        summary = _verify(stage)
        if any(cut[k] != summary[k] for k in ("run", "revision", "total")):
            raise Corrupt("La revisión del corte cambió.")
        summary["cut_utc"] = cut["cut_utc"]
        result = paquete.create(stage, target, summary)
    return dict(copia=target.name, **summary, **result)


def ensayo(nombre):
    """Extrae, verifica y retira el contenido sin abrir una instancia de servicio."""
    target = _target(nombre)
    with paquete.temp() as work:
        restored = work / "prueba"
        index = paquete.open_backup(target, restored)
        meta = index["metadata"]
        if meta.get("kind") != "centro7":
            raise Corrupt("La copia no corresponde al centro integrado.")
        summary = _verify(restored)
        if any(meta.get(k) != v for k, v in summary.items()):
            raise Corrupt("El índice no coincide con la restauración.")
        return dict(
            copia=target.name, **summary, cut_utc=meta["cut_utc"], files=len(index["files"])
        )
