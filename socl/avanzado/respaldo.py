"""Corte del turno avanzado. La instancia operativa sólo se abre en modo de lectura."""

import json
import re
import shutil
import sqlite3
import time
from contextlib import closing
from datetime import UTC, datetime

from integraciones.continuidad import paquete

from .archivo import BASE, Corrupt, Ledger, secure


def _files():
    """Inventario limitado al turno, nunca recorre copias de validación o aulas."""
    paths = [BASE / "operacion" / "turno.key"]
    paths.extend(p for p in (BASE / "cliente.dpapi", BASE / "accesos.jsonl") if secure(p).exists())
    paths.extend(BASE.glob("u-*.dpapi"))
    result = {}
    for path in paths:
        info = secure(path).stat()
        result[path] = (info.st_dev, info.st_ino, info.st_size, info.st_mtime_ns)
    return result


def _snapshot(origin, target):
    # La primera lectura fija la revisión. Nunca instanciar Ledger sobre el origen:
    # su inicialización también admite crear una nueva base cuando faltan ambos archivos.
    deadline = time.monotonic() + 60

    def progress(status, remaining, total):
        if time.monotonic() > deadline:
            raise TimeoutError("Corte de turno ocupado. Reintentá en pausa.")

    with closing(sqlite3.connect(origin.as_uri() + "?mode=ro", uri=True, timeout=3)) as source:
        source.execute("PRAGMA query_only=ON")
        source.execute("PRAGMA trusted_schema=OFF")
        source.execute("BEGIN")
        revision = source.execute("SELECT max(revision) FROM ledger").fetchone()[0]
        cut = datetime.now(UTC).isoformat(timespec="milliseconds").replace("+00:00", "Z")
        with closing(sqlite3.connect(target)) as dest:
            source.backup(dest, pages=256, progress=progress, sleep=0.05)
    return revision, cut


def _check(folder, revision):
    with closing(Ledger(folder)) as ledger:
        if (
            not ledger.state
            or ledger.revision != revision
            or ledger.state.get("run") != ledger.run
            or ledger.db.execute("PRAGMA integrity_check").fetchall() != [("ok",)]
        ):
            raise Corrupt("Corte de turno inconsistente.")
        return dict(run=ledger.run, revision=ledger.revision, total=ledger.total)


def _copy(work):
    origin = secure(BASE / "operacion" / "turno.sqlite")
    key = secure(origin.with_suffix(".key"))
    if not origin.exists() or not key.exists():
        raise Corrupt("Falta el archivo del turno o su clave.")
    stage = work / "etapa6"
    folder = stage / "operacion"
    folder.mkdir(parents=True)
    before = _files()
    revision, cut = _snapshot(origin, folder / origin.name)
    for path in before:
        dest = stage / path.relative_to(BASE)
        shutil.copyfile(secure(path), dest)
        if path.name == "accesos.jsonl":
            with dest.open("rb") as records:
                for row in records:
                    if not row.endswith(b"\n") or not isinstance(json.loads(row), dict):
                        raise Corrupt("Registro de accesos incompleto.")
    if before != _files():
        raise Corrupt("Cambió la clave o el registro de acceso. Reintentá el corte.")
    return dict(kind="turno", cut_utc=cut, **_check(folder, revision))


def backup(nombre):
    """Publica una copia cifrada verificada y devuelve un resumen sin secretos."""
    if not isinstance(nombre, str) or not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_-]{0,33}", nombre):
        raise ValueError(
            "Nombre inválido. Usá hasta 34 letras o números ASCII, guion o guion bajo."
        )
    target = paquete.named("copias", "turno-" + nombre)
    if target.exists():
        raise FileExistsError("Ya existe esa copia de turno.")
    with paquete.temp() as work:
        stage = work / "archivos"
        metadata = _copy(stage)
        result = paquete.create(stage, target, metadata)
    return json.dumps(dict(copia=target.name, **metadata, **result), ensure_ascii=False)
