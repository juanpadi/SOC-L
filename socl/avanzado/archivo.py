"""Un escritor por ejercicio. Ledger y estado se confirman en una misma transacción."""

import hashlib
import hmac
import json
import os
import sqlite3
import time
import zlib
from pathlib import Path

from integraciones.continuidad.custodia import ROOT, private
from socl.ubicacion import en_unidad_local

BASE = ROOT / ".local" / "etapa6"


class Invalid(ValueError):
    """Petición fuera de las reglas del turno."""


class Forbidden(Invalid):
    """Se deniega por rol o por separación de funciones."""


class Corrupt(RuntimeError):
    """Lectura o escritura no confiable."""


def check(test, message):
    if not test:
        raise Invalid(message)


def canon(obj):
    return json.dumps(
        obj, ensure_ascii=False, sort_keys=True, separators=(",", ":"), allow_nan=False
    ).encode()


def wall():
    return time.time_ns() // 1_000_000


def secure(path):
    if (
        path.resolve() != path
        or not path.is_relative_to(ROOT / ".local")
        or not en_unidad_local(path)
        or (path.exists() and (not path.is_file() or path.stat().st_nlink != 1))
    ):
        raise Corrupt("Ruta del turno inválida.")
    return path


class Ledger:
    def __init__(self, folder: Path):
        private(folder)
        key, db = secure(folder / "turno.key"), secure(folder / "turno.sqlite")
        if key.exists() != db.exists():
            raise Corrupt("Falta parte del archivo. Conservá la copia original.")
        fresh = not key.exists()
        if fresh:
            with key.open("xb") as out:
                out.write(os.urandom(32))
        self.key = key.read_bytes()
        if len(self.key) != 32:
            raise Corrupt("Clave inválida.")
        self.db = sqlite3.connect(db, check_same_thread=False, timeout=3)
        try:
            if fresh:
                self.db.executescript("""
                    CREATE TABLE ledger (revision INTEGER PRIMARY KEY, run TEXT NOT NULL, data BLOB NOT NULL, mac BLOB NOT NULL);
                    CREATE TABLE checkpoint (id INTEGER PRIMARY KEY CHECK(id=1), state BLOB NOT NULL);
                """)
            self.revision = 0
            self.head = bytes(32)
            self.samples = []
            self.notes = []
            self.total = 0
            self.run = None
            self.state = None
            self.version = self._version()
            digest = None
            for number, run, body, mac in self.db.execute("SELECT * FROM ledger ORDER BY revision"):
                if number != self.revision + 1 or not hmac.compare_digest(
                    mac, self.sign(run, body)
                ):
                    raise Corrupt("Cadena de decisiones alterada.")
                event = json.loads(zlib.decompress(body))
                digest = event["digest"]
                self.collect(run, event)
                self.head = mac
                self.revision = number
            row = self.db.execute("SELECT state FROM checkpoint WHERE id=1").fetchone()
            if row and hashlib.sha256(row[0]).hexdigest() == digest:
                self.state = json.loads(row[0])
            elif row or self.revision or not fresh:
                raise Corrupt("Punto de control ausente o inconsistente.")
            self.verify()
        except BaseException:
            self.close()
            raise

    def sign(self, run, body):
        return hmac.digest(
            self.key,
            b"socl.turno.v1"
            + self.head
            + (self.revision + 1).to_bytes(8, "big")
            + run.encode()
            + body,
            "sha256",
        )

    def collect(self, run, event):
        if self.run != run:
            self.samples, self.notes, self.run, self.total = [], [], run, 0
        self.samples = (self.samples + event["tm"])[-2048:]
        self.total += len(event["tm"])
        self.notes = (self.notes + event["events"])[-512:]

    def receptions(self, offset=0, start=None, end=None, limit=64):
        """Lectura del ciclo autenticado al abrir, sin sustituir UTC por el orden de entrega."""
        self.verify()
        if start is None and offset >= self.total - len(self.samples):
            first = offset - self.total + len(self.samples)
            return self.samples[first : first + limit]
        result = []
        for (raw,) in self.db.execute(
            "SELECT data FROM ledger WHERE run=? ORDER BY revision", (self.run,)
        ):
            rows = json.loads(zlib.decompress(raw))["tm"]
            if offset >= len(rows):
                offset -= len(rows)
                continue
            for row in rows[offset:]:
                if start is None or start <= row["utc"] <= end:
                    result.append(row)
                    if len(result) == limit:
                        break
            if len(result) == limit:
                break
            offset = 0
        self.verify()
        return result

    def _version(self):
        return self.db.execute("PRAGMA data_version").fetchone()[0]

    def verify(self):
        if self.version != self._version():
            raise Corrupt("Escritura externa detectada. Turno bloqueado.")

    def commit(self, state, actor, action, events, tm):
        raw = canon(state)
        event = dict(
            actor=actor,
            action=action,
            wall=wall(),
            digest=hashlib.sha256(raw).hexdigest(),
            events=events,
            tm=tm,
        )
        body = zlib.compress(canon(event), 3)
        run = state["run"]
        mac = self.sign(run, body)
        with self.db:
            self.db.execute("BEGIN IMMEDIATE")
            self.verify()
            self.db.execute(
                "INSERT INTO ledger VALUES(?,?,?,?)", (self.revision + 1, run, body, mac)
            )
            self.db.execute("INSERT OR REPLACE INTO checkpoint VALUES(1,?)", (raw,))
        self.collect(run, event)
        self.revision += 1
        self.head = mac
        self.state = state

    def close(self):
        self.db.close()
