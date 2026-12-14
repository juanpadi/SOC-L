"""Observación local del control. Sin transporte, escrituras SQLite ni órdenes."""

import hashlib
import hmac
import json
import math
import os
import secrets
import shutil
import sqlite3
from collections import Counter
from contextlib import ExitStack, closing
from datetime import UTC, datetime
from pathlib import Path
from tempfile import TemporaryDirectory
from threading import Event, Thread
from time import monotonic

from socl.ubicacion import en_unidad_local

from .archive import IntegrityFault, encode
from .exportar import archive_ref, event_totals, project_event
from .flight import Flight
from .paquete import encode_tm

BLOCK = 256
FILE_LIMIT = 1 << 20
EVENT_FILES = ("eventos.1.jsonl", "eventos.jsonl")


def _validate(path):
    if path.is_symlink() or path.is_junction():
        raise OSError("No se admiten enlaces en la salida.")
    if path.exists() and (not path.is_file() or path.stat().st_nlink != 1):
        raise OSError("Se requiere un archivo regular sin enlaces.")


def _require(condition):
    if not condition:
        raise IntegrityFault("No coincide el corte de observación.")


def _check_rows(store, table, rows, previous, start):
    """Verificar la continuidad de una porción fuera del bloqueo del motor."""
    parsed = []
    _require(isinstance(previous, str))
    for index, (seq, utc, body, tag) in enumerate(rows, start):
        _require(seq == index and isinstance(body, str))
        _require(
            isinstance(tag, str)
            and tag.isascii()
            and hmac.compare_digest(tag, store.sign(table, previous, body))
        )
        row = json.loads(body)
        _require(row["seq"] == seq and row["utc"] == utc)
        parsed.append(row)
        previous = tag
    return parsed, previous


def _age(now, iso):
    return max(0, int((now - datetime.fromisoformat(iso)).total_seconds()))


def _block_start(total):
    """Primer evento del bloque anterior o 1 mientras sólo exista el actual."""
    return max(1, ((total - 1) // BLOCK - 1) * BLOCK + 1)


class Observador:
    """Un productor por ejecución. El llamador conserva el bloqueo exclusivo del escenario."""

    def __init__(self, mission, destino: Path, escenario: str, *, interval=5.0, publish_tm=False):
        if not math.isfinite(interval) or interval <= 0:
            raise ValueError("El intervalo debe ser positivo.")
        self.mission = mission
        self.destino = destino
        self.interval = interval
        self.publish_tm = publish_tm
        self._tm_cursor = 0
        self._tm_prev = ""
        self._tm_pending = b""
        self.archive_id = archive_ref(mission.store, escenario)
        self.run_id = mission.run_id or secrets.token_hex(16)
        self.ready = Event()
        self._stop = Event()
        self.thread = Thread(target=self._run, name="socl-observacion", daemon=True)
        self.errors = 0
        self.last_error = None
        self._sample_seq = 0
        self._published = None
        self._missed = 0
        self._counts = Counter()
        self._counted = 0
        self._previous_tag = ""
        self._last = None
        self._invalid = False
        self._pending_at = None
        self._repair = False

    def __enter__(self):
        self.thread.start()
        return self

    def __exit__(self, *exc):
        self._stop.set()
        self.thread.join(timeout=2)

    def _error(self, exc):
        self.errors += 1
        self.last_error = type(exc).__name__

    def _run(self):
        # El propagador privado evita compartir la caché de efemérides con el motor.
        with ExitStack() as resources:
            flight = None
            while not self._stop.is_set():
                start = monotonic()
                try:
                    if flight is None:
                        flight = resources.enter_context(closing(Flight()))
                    self._tick(flight)
                except Exception as exc:
                    # Una salida ocupada o sin espacio no debe detener el control.
                    self._error(exc)
                self._stop.wait(max(0.01, self.interval - (monotonic() - start)))

    def _publish(self, name, payload):
        if len(payload) > FILE_LIMIT:
            raise OSError("Se superó el tamaño de observación.")
        path = self.destino / name
        _validate(path)
        if not en_unidad_local(self.destino) or self.destino.resolve() != self.destino:
            raise OSError("La observación requiere una carpeta local del proyecto sin enlaces.")
        self.destino.mkdir(parents=True, exist_ok=True)
        with TemporaryDirectory(dir=self.destino, prefix=".observacion-") as folder:
            tmp = Path(folder) / name
            with tmp.open("xb") as stream:
                stream.write(payload)
                stream.flush()
                os.fsync(stream.fileno())
            if not self._stop.is_set():
                _validate(path)
                tmp.replace(path)

    def _capture(self):
        # Nada de propagación, HMAC, escritura o recuentos globales en esta sección.
        # Evitamos Archive.read/verify, que ante un fallo cambian el estado del control.
        store = self.mission.store
        if not store.lock.acquire(blocking=False):
            return None
        try:
            _require(not store.compromised)
            db = store.db
            if db.in_transaction:
                return None
            checkpoint = db.execute("SELECT body,tag FROM checkpoint WHERE id=1").fetchone()
            tm = db.execute("SELECT seq,utc,body,tag FROM tm ORDER BY seq DESC LIMIT 2").fetchall()
            tail = db.execute(
                "SELECT seq,utc,body,tag FROM events ORDER BY seq DESC LIMIT 2"
            ).fetchall()
            _require(checkpoint and tm and tail)
            total = tail[0][0]
            first = _block_start(total)
            if total != self._published or self._repair:
                tail = db.execute(
                    "SELECT seq,utc,body,tag FROM events WHERE seq>=? ORDER BY seq LIMIT ?",
                    (first - 1, BLOCK * 2 + 1),
                ).fetchall()[::-1]
            prefix = []
            if self._counted < total:
                prefix = db.execute(
                    "SELECT seq,utc,body,tag FROM events WHERE seq>? ORDER BY seq LIMIT ?",
                    (self._counted, BLOCK),
                ).fetchall()
            pages = db.execute("PRAGMA page_count").fetchone()[0]
            size = db.execute("PRAGMA page_size").fetchone()[0]
            return checkpoint, tm, tail, prefix, pages * size
        finally:
            store.lock.release()

    def _verified(self, capture):
        (body, tag), tm, tail, prefix, db_bytes = capture
        store = self.mission.store
        _require(
            isinstance(tag, str)
            and tag.isascii()
            and hmac.compare_digest(tag, store.sign("checkpoint", body))
        )
        state = json.loads(body)
        seq, head = state["heads"]["tm"]
        _require(tm[0][0] == seq and (seq == 1 or len(tm) == 2 and tm[1][0] == seq - 1))
        samples, end = _check_rows(store, "tm", tm[:1], tm[1][3] if seq > 1 else "", seq)
        _require(end == head and samples[0] == state["tm"])

        total, head = state["heads"]["events"]
        _require(tail[0][0] == total and total >= self._counted)
        _require(self._published is None or total >= self._published)
        first = _block_start(total)
        start = first if total != self._published or self._repair else total
        _require(len(tail) == total - start + 1 + int(start > 1))
        previous = tail.pop()[3] if start > 1 else ""
        rows, end = _check_rows(store, "events", reversed(tail), previous, start)
        _require(end == head)

        # El primer arranque sobre una misión extensa entrega de inmediato los eventos
        # recientes. Reconstruye los contadores históricos en bloques independientes.
        if self._counted < total:
            _require(prefix)
            chunk, end = _check_rows(store, "events", prefix, self._previous_tag, self._counted + 1)
            if chunk[-1]["seq"] == total:
                _require(end == head)
            counts = Counter(project_event(store, row, self.archive_id)["kind"] for row in chunk)
            self._counts.update(counts)
            self._counted = chunk[-1]["seq"]
            self._previous_tag = end
        return state, rows, db_bytes

    def _packets(self, state):
        """Copiar como máximo un bloque por corte, sin poner la base al alcance del lector."""
        total, head = state["heads"]["tm"]
        cursor = self._tm_cursor
        if cursor == total:
            return
        start = cursor - cursor % BLOCK + 1
        end = min(start + BLOCK - 1, total)
        store = self.mission.store
        if not store.lock.acquire(blocking=False):
            return
        try:
            if store.db.in_transaction:
                return
            _require(not store.compromised)
            data = store.db.execute(
                "SELECT seq,utc,body,tag FROM tm WHERE seq>? AND seq<=? ORDER BY seq",
                (cursor, end),
            ).fetchall()
        finally:
            store.lock.release()
        _require(len(data) == end - cursor)
        samples, tag = _check_rows(store, "tm", data, self._tm_prev, cursor + 1)
        _require(end != total or tag == head)
        out = bytearray(self._tm_pending)
        for sample in samples:
            trace = sample.pop("trace", None)
            packet = encode_tm(sample)
            if trace is not None:
                _require(hashlib.sha256(packet).hexdigest() == trace["packet_sha256"])
            out.extend(packet)
        self._publish(f"tm-{self.archive_id}-{start:010d}.bin", bytes(out))
        self._tm_cursor = end
        self._tm_prev = tag
        self._tm_pending = bytes(out) if end % BLOCK else b""

    def _events(self, rows):
        total = rows[-1]["seq"]
        if total == self._published and not self._repair:
            return
        lines = [
            (encode(project_event(self.mission.store, row, self.archive_id)) + "\n").encode()
            for row in rows
        ]
        current = (total - 1) % BLOCK + 1
        old = (self._published or 1) - 1
        if self._repair or self._published is None or old // BLOCK != (total - 1) // BLOCK:
            self._publish(EVENT_FILES[0], b"".join(lines[:-current]))
        self._publish(EVENT_FILES[1], b"".join(lines[-current:]))
        if self._published is not None:
            self._missed += max(0, rows[0]["seq"] - self._published - 1)
        self._published = total
        self._pending_at = None

    def _tick(self, flight):
        now = datetime.now(UTC)
        tick = monotonic()
        mission = self.mission
        self._repair = any(not (self.destino / name).is_file() for name in EVENT_FILES)
        workers = mission.segment.workers if mission.segment else {}
        values = dict(
            heartbeat=int(now.timestamp()),
            control_alive=int(not mission.stopped.is_set()),
            nandu_alive=int("nandu" in workers and workers["nandu"].is_alive()),
            enlace_alive=int("enlace" in workers and workers["enlace"].is_alive()),
            motor_fault=int(bool(mission.fault)),
            clock_alive=int(bool(mission.thread and mission.thread.is_alive())),
            snapshot_valid=0,
            snapshot_age_s=0 if self._last is None else int(tick - self._last[0]),
            counters_complete=0,
            integrity_known=int(self._invalid),
            integrity_ok=0,
            integrity_age_s=_age(now, mission.verified),
            real_interval_ms=0,
            mission_interval_ms=0,
            tm_received_delta=0,
            tm_hz_real=0.0,
            tm_hz_mission=0.0,
        )
        if self._last is None:
            mission_ms = 0
            status = dict(
                db_bytes=0,
                events_total=0,
                tm_total=0,
                rate=0,
                link_up=0,
                link_expected=0,
                link_unexpected_loss=0,
                tm_age_s=0,
                alarm_active=0,
            )
        else:
            _, mission_ms, status = self._last
        try:
            capture = None if self._invalid else self._capture()
            if capture is not None:
                state, rows, db_bytes = self._verified(capture)
                t = state["t"]
                mission_ms = state["epoch"] + 1000 * t
                expected = bool(flight.at(t)["link"])
                status = dict(
                    db_bytes=db_bytes,
                    events_total=state["heads"]["events"][0],
                    tm_total=state["heads"]["tm"][0],
                    rate=state["rate"],
                    link_up=int(bool(state["link"])),
                    link_expected=int(expected),
                    link_unexpected_loss=int(expected and not state["link"]),
                    tm_age_s=t - state["tm"]["t"],
                    alarm_active=int(state["alarm"] is not None),
                )
                values.update(
                    snapshot_valid=1,
                    snapshot_age_s=0,
                    integrity_known=1,
                    integrity_ok=1,
                    counters_complete=int(self._counted == status["events_total"]),
                )
                if self._last is not None:
                    prev_tick, prev_ms, prev = self._last
                    elapsed = max(0, round((tick - prev_tick) * 1000))
                    simulated = mission_ms - prev_ms
                    delta = status["tm_total"] - prev["tm_total"]
                    _require(delta >= 0 and simulated >= 0)
                    values.update(
                        real_interval_ms=elapsed,
                        mission_interval_ms=simulated,
                        tm_received_delta=delta,
                        tm_hz_real=round(1000 * delta / elapsed, 6) if elapsed else 0.0,
                        tm_hz_mission=round(1000 * delta / simulated, 6) if simulated else 0.0,
                    )
                try:
                    self._events(rows)
                except OSError as exc:
                    if self._pending_at is None:
                        self._pending_at = tick
                    self._error(exc)
                if self.publish_tm:
                    try:
                        self._packets(state)
                    except (ValueError, OSError) as exc:
                        self._error(exc)
        except IntegrityFault as exc:
            self._invalid = True
            values.update(snapshot_valid=0, integrity_known=1, integrity_ok=0)
            self._error(exc)
        except sqlite3.Error as exc:
            # El error de consulta no basta para certificar corrupción.
            self._error(exc)
        counts = self._counts
        pending = max(0, status["events_total"] - (self._published or 0))
        values.update(
            **status,
            **event_totals(counts),
            storage_free_bytes=shutil.disk_usage(self.destino.anchor).free,
            los_total=counts["LOS"],
            alarms_total=counts["ALARMA"],
            processing_errors_total=counts["TC FALLIDO"] + counts["FALLO IPC"],
            export_errors_total=self.errors,
            events_missed_total=self._missed,
            events_pending=pending,
            export_lag_s=0 if self._pending_at is None else int(tick - self._pending_at),
        )
        sample = dict(
            schema="socl.metrics.v1",
            archive_id=self.archive_id,
            run_id=self.run_id,
            sample_seq=self._sample_seq + 1,
            observed_at=now.isoformat(timespec="milliseconds").replace("+00:00", "Z"),
            mission_ms=mission_ms,
            exercise=True,
            values=values,
        )
        self._publish("metricas.json", (encode(sample) + "\n").encode())
        self._sample_seq += 1
        if values["snapshot_valid"]:
            self._last = tick, mission_ms, status
        self.ready.set()
