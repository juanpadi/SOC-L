"""Archivo local. Un escritor, transacciones cortas y dos cadenas de integridad."""

import hashlib
import hmac
import json
import secrets
import sqlite3
import threading
from contextlib import contextmanager
from datetime import UTC, datetime
from pathlib import Path


def encode(obj):
    return json.dumps(obj, sort_keys=True, separators=(",", ":"), allow_nan=False)


class IntegrityFault(RuntimeError):
    pass


class Archive:
    """El checkpoint sella ambas cabeceras y el padrón en la misma transacción."""

    def __init__(self, directory: Path):
        directory.mkdir(parents=True, exist_ok=True)
        path, key = directory / "mission.sqlite", directory / "integrity.key"
        if key.exists() != path.exists():
            raise IntegrityFault("Se requieren juntos la base de misión y su clave.")
        new = not path.exists()
        if new:
            with key.open("xb") as handle:
                handle.write(secrets.token_bytes(32))
        self.key = key.read_bytes()
        if len(self.key) != 32:
            raise IntegrityFault("Clave de integridad ausente o truncada")
        self.lock = threading.RLock()
        self.compromised = False
        self.run_id = None  # Contexto efímero para todos los eventos del escritor activo.
        self.db = sqlite3.connect(path, check_same_thread=False)
        try:
            with self._guard():
                self.db.executescript("""
                    PRAGMA journal_mode=DELETE;
                    PRAGMA synchronous=FULL;
                    PRAGMA temp_store=MEMORY;
                """)
                if new:
                    self._initialize()
                self.verify()
        except BaseException:
            self.db.close()
            raise

    def _initialize(self):
        # Una base existente nunca se reconstruye de forma implícita.
        self.db.executescript("""
            BEGIN IMMEDIATE;
            CREATE TABLE IF NOT EXISTS checkpoint (
                id INTEGER PRIMARY KEY CHECK(id=1), body TEXT, tag TEXT);
            CREATE TABLE IF NOT EXISTS tm (
                seq INTEGER PRIMARY KEY, utc INTEGER, body TEXT, tag TEXT);
            CREATE INDEX IF NOT EXISTS time_index ON tm(utc);
            CREATE TABLE IF NOT EXISTS events (
                seq INTEGER PRIMARY KEY, utc INTEGER, body TEXT, tag TEXT);
            CREATE TABLE IF NOT EXISTS accounts (
                name TEXT PRIMARY KEY, role TEXT, digest TEXT, tag TEXT);
        """)
        with self.db:
            self._checkpoint(
                {"heads": {"tm": [0, ""], "events": [0, ""]}, "roster": self.sign("roster", [])}
            )

    def sign(self, *parts):
        return hmac.new(self.key, encode(parts).encode(), hashlib.sha256).hexdigest()

    def _fail(self, detail):
        # Solo abrir una instancia después de recuperar el archivo permite reanudar.
        self.compromised = True
        raise IntegrityFault(detail)

    @contextmanager
    def _guard(self):
        with self.lock:
            if self.compromised:
                raise IntegrityFault("Archivo bloqueado por fallo de integridad")
            try:
                yield
            except sqlite3.DatabaseError as exc:
                # Un bloqueo transitorio de otro proceso no prueba corrupción.
                if getattr(exc, "sqlite_errorcode", None) in (
                    sqlite3.SQLITE_BUSY,
                    sqlite3.SQLITE_LOCKED,
                ):
                    raise
                self._fail("SQLite no pudo verificar o conservar el archivo de misión")

    def _check_tag(self, tag, detail, *parts):
        if not (
            isinstance(tag, str) and tag.isascii() and hmac.compare_digest(tag, self.sign(*parts))
        ):
            self._fail(detail)

    def _accounts(self):
        # Una cuenta anterior puede tener una firma individual válida. El sello
        # del conjunto vincula cada nombre con la versión vigente de esa cuenta.
        records, roster = {}, []
        for name, role, digest, tag in self.db.execute(
            "SELECT name,role,digest,tag FROM accounts ORDER BY name"
        ):
            if not all(isinstance(x, str) for x in (name, role, digest)):
                self._fail("Cuenta ilegible")
            self._check_tag(tag, "Cuenta modificada", "account", name, role, digest)
            records[name] = (role, digest)
            roster.append((name, tag))
        return records, self.sign("roster", roster)

    def _snapshot(self):
        rows = self.db.execute("SELECT id,body,tag FROM checkpoint LIMIT 2").fetchall()
        if len(rows) != 1 or rows[0][0] != 1 or not isinstance(rows[0][1], str):
            self._fail("Checkpoint ausente o inválido")
        _, body, tag = rows[0]
        self._check_tag(tag, "Estado de misión alterado", "checkpoint", body)
        state = json.loads(body)
        records, roster = self._accounts()
        if not hmac.compare_digest(state.get("roster", ""), roster):
            self._fail("Padrón de cuentas inconsistente")
        return state, records

    def read(self):
        with self._guard():
            return self._snapshot()[0]

    def _checkpoint(self, state):
        body = encode(state)
        self.db.execute(
            "INSERT OR REPLACE INTO checkpoint VALUES(1,?,?)", (body, self.sign("checkpoint", body))
        )

    @contextmanager
    def transaction(self):
        with self._guard(), self.db:
            self.db.execute("BEGIN IMMEDIATE")
            state = self.read()
            yield state
            self._checkpoint(state)

    def append(self, state, table, row):
        seq, previous = state["heads"][table]
        row["seq"] = seq + 1
        body = encode(row)
        tag = self.sign(table, previous, body)
        self.db.execute(f"INSERT INTO {table} VALUES(?,?,?,?)", (seq + 1, row["utc"], body, tag))
        state["heads"][table] = [seq + 1, tag]

    def event(
        self,
        state,
        kind,
        detail,
        actor="sistema",
        severity="info",
        *,
        tc_id=None,
        tm_seq=None,
        reason=None,
    ):
        context = dict(run_id=self.run_id, tc_id=tc_id, tm_seq=tm_seq, reason=reason)
        self.append(
            state,
            "events",
            dict(
                utc=state["epoch"] + state["t"] * 1000,
                kind=kind,
                detail=detail,
                actor=actor,
                severity=severity,
                **{k: v for k, v in context.items() if v is not None},
                real=datetime.now(UTC).isoformat(timespec="seconds"),
            ),
        )

    def account(self, name):
        with self._guard():
            return self._snapshot()[1].get(name)

    def set_account(self, name, role, digest):
        with self.transaction() as s:
            self.db.execute(
                "INSERT OR REPLACE INTO accounts VALUES(?,?,?,?)",
                (name, role, digest, self.sign("account", name, role, digest)),
            )
            s["roster"] = self._accounts()[1]
            self.event(s, "CUENTA", f"{name} · {role}", "consola local")

    def rows(self, table, limit, start=0, end=2**63 - 1):
        with self._guard():
            self.read()
            result = self.db.execute(
                f"SELECT body FROM {table} WHERE utc BETWEEN ? AND ? ORDER BY seq DESC LIMIT ?",
                (start, end, limit),
            )
            try:
                return [json.loads(body) for (body,) in result]
            except (TypeError, ValueError):
                self._fail(f"Registro ilegible en {table}")

    def verify(self):
        with self._guard():
            s = self.read()
            for table in ("tm", "events"):
                count, prev = 0, ""
                for seq, utc, body, tag in self.db.execute(
                    f"SELECT seq,utc,body,tag FROM {table} ORDER BY seq"
                ):
                    count += 1
                    if not isinstance(body, str):
                        self._fail(f"Registro ilegible en {table} #{seq}")
                    self._check_tag(tag, f"Firma inválida en {table} #{seq}", table, prev, body)
                    row = json.loads(body)
                    if seq != count or row["seq"] != seq or row["utc"] != utc:
                        self._fail(f"Discontinuidad en {table} #{seq}")
                    prev = tag
                if s["heads"][table] != [count, prev]:
                    self._fail(f"Cabecera inconsistente en {table}")
            return datetime.now(UTC).isoformat(timespec="seconds")

    def close(self):
        self.db.close()
