"""Custodia del lanzador. No hay IPC web con privilegios sobre el equipo."""

import json
import os
import re
import secrets
import time
from contextlib import closing
from datetime import UTC, datetime

from integraciones.continuidad.custodia import ROOT, private, protect, recover
from socl.__main__ import exclusive
from socl.avanzado.acceso import Access
from socl.avanzado.archivo import Ledger, canon, check, secure, wall

BASE = ROOT / ".local/campus"
if token := os.environ.get("SOCL_VALIDACION_ESSENTIAL"):
    check(re.fullmatch("[0-9a-f]{16}", token), "Identificador inválido de ensayo.")
    BASE = ROOT / ".local/etapa8/ensayos" / token
ADDRESS = {
    "Essential": ("127.0.0.11", 8768),
    "Operations": ("127.0.0.15", 8768),
    "Cyber Range": ("127.0.0.15", 8768),
}


def folder(key):
    check(
        isinstance(key, str) and re.fullmatch("[a-f0-9]{16}", key),
        "Identificador de práctica inválido.",
    )
    path = BASE / "libros" / key
    check(path.resolve() == path and not path.is_junction(), "Carpeta fuera del laboratorio.")
    return path


def save(path, data):
    tmp = secure(path.with_name(secrets.token_hex(8) + ".tmp"))
    try:
        with tmp.open("xb") as f:
            f.write(protect(canon(data), b"campus8/" + path.name.encode()))
        for _ in range(6):
            try:
                tmp.replace(secure(path))
                return
            except PermissionError:
                time.sleep(0.03)
        raise OSError("Archivo de control en uso.")
    finally:
        tmp.unlink(missing_ok=True)


def read(path):
    return json.loads(recover(secure(path).read_bytes(), b"campus8/" + path.name.encode()))


def info(recent=True):
    try:
        record = read(BASE / "pulso.local")
    except FileNotFoundError:
        return {}
    if recent and (
        not -2000 <= wall() - record["ts"] < 15000 or record["state"] in ("cerrado", "error")
    ):
        return {}
    return record


def log(event, result, ref=""):
    check(re.fullmatch("[a-z_]{1,30}", event), "Acción no válida.")
    with secure(BASE / "operaciones.jsonl").open("ab") as out:
        out.write(canon(dict(wall=wall(), action=event, status=result, ref=ref)) + b"\n")


def origin(profile):
    host, port = ADDRESS[profile]
    return f"http://{host}:{port}"


def grant(current):
    check(current and current["state"] == "listo", "Esperá la preparación del Hub.")
    url = origin(current["profile"]) + "/"
    if current["profile"] == "Essential":
        ticket = secrets.token_urlsafe(32)
        save(
            BASE / "ingreso.local", dict(sid=current["sid"], secret=ticket, expires=wall() + 45000)
        )
        url += "#inicio=" + ticket
    log("abrir", "solicitado", current["sid"])
    return url


def cancel():
    entry = info()
    check(entry, "Sin un proceso de prácticas vigente.")
    save(BASE / "cierre.local", dict(sid=entry["sid"], at=wall()))
    log("detener", "solicitado", entry["sid"])


def stopped(sid):
    path = secure(BASE / "cierre.local")
    return path.exists() and read(path).get("sid") == sid


class Device:
    role = "participante"

    def __init__(self, uid):
        self.sub = uid
        self.revoked = False

    def check(self):
        check(not self.revoked, "Sesión cerrada.")

    def logout(self):
        self.revoked = True


class Local(Access):
    def __init__(self, path, sid):
        super().__init__(path)
        self.sid = sid

    def provider(self):
        return None

    def exchange(self, token):
        path = secure(BASE / "ingreso.local")
        with self.lock:
            if not path.exists() or not isinstance(token, str) or not token.isascii():
                return None
            issue = read(path)
            if (
                issue["sid"] != self.sid
                or not 0 < issue["expires"] - wall() <= 45000
                or not secrets.compare_digest(issue["secret"], token)
            ):
                return None
            path.unlink()
        return Device(self.sid)

    def resolve(self, uid, role):
        check(uid == self.sid and role == "participante", "Acceso exclusivo de práctica.")
        return "local-" + uid, ["controller", "planner", "engineer", "station"]


class Federated(Access):
    def __init__(self):
        super().__init__(BASE / "acceso", campus=True)
        self.permissions = Access()

    def resolve(self, uid, role):
        return self.campus_roles(uid, role, self.permissions)


def snapshot(key, restore=False):
    """Corte offline del libro de práctica. Una restauración siempre se abre con otra ruta."""
    import shutil

    from integraciones.continuidad import paquete

    path = paquete.named("copias", "practica-" + folder(key).name)
    if BASE.parent == ROOT / ".local/etapa8/ensayos":
        path = paquete.safe(paquete.BASE / "validacion-campus" / path.name)
    with exclusive(BASE), paquete.temp() as tmp:
        stage = tmp / "contenido"
        if not restore:
            source = folder(key)
            check(source.is_dir(), "Libro inexistente.")
            stage.mkdir()
            for name in ("turno.key", "turno.sqlite"):
                shutil.copyfile(secure(source / name), stage / name)
        else:
            index = paquete.open_backup(path, stage)
            check(
                index["metadata"].get("kind") == "practica"
                and {p.name for p in stage.iterdir()} == {"turno.sqlite", "turno.key"},
                "Paquete ajeno al Hub.",
            )
        with closing(Ledger(stage)) as book:
            check(
                book.state
                and book.state.get("course")
                and book.db.execute("PRAGMA integrity_check").fetchone() == ("ok",),
                "Registro inconsistente.",
            )
            meta = dict(
                kind="practica",
                run=book.run,
                revision=book.revision,
                total=book.total,
                head=book.head.hex(),
                cut_utc=datetime.now(UTC).isoformat(),
            )
        if restore:
            check(
                all(
                    index["metadata"].get(k) == meta[k]
                    for k in ("run", "revision", "total", "head")
                ),
                "Restauración incongruente.",
            )
            key = secrets.token_hex(8)
            check(not folder(key).exists(), "Destino ocupado.")
            stage.rename(folder(key))
            private(folder(key))
            save(BASE / "ultimo.local", dict(key=key))
        else:
            paquete.create(stage, path, meta)
        log("recuperar" if restore else "respaldar", "ok", key)
        return key
