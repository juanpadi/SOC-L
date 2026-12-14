"""Observador sobre misiones de G descartables. No se abren sockets."""

import json
import sqlite3
import unittest
from contextlib import closing
from datetime import datetime
from pathlib import Path
from threading import Event
from unittest.mock import patch

from socl.archive import Archive
from socl.exportar import exportar
from socl.flight import Flight
from socl.ipc import SegmentFault
from socl.mission import Mission, Rejected
from socl.observacion import EVENT_FILES, FILE_LIMIT, Observador
from socl.ubicacion import en_unidad_local
from tests.temporales import TemporaryDirectory

TMP = Path(__file__).resolve().parents[1] / ".local" / "tmp"


class ObservationTests(unittest.TestCase):
    def setUp(self):
        self.assertTrue(en_unidad_local(TMP))
        self.assertEqual(TMP.resolve(), TMP)
        TMP.mkdir(parents=True, exist_ok=True)
        self.root = Path(self.enterContext(TemporaryDirectory(dir=TMP, prefix="observacion-")))
        self.out = self.root / "salida"
        self.metrics = self.out / "metricas.json"
        self.flight = self.enterContext(closing(Flight()))

    def open(self, modular=False):
        self.store = Archive(self.root / "origen")
        self.mission = self.enterContext(closing(Mission(self.store, modular=modular)))
        self.obs = Observador(self.mission, self.out, "etapa3", interval=0.05)

    def action(self, code):
        return self.mission.action("actor-privado", "operador", code, self.store.read()["rev"])

    def sample(self, tick=10):
        with patch("socl.observacion.monotonic", return_value=tick):
            self.obs._tick(self.flight)
        return json.loads(self.metrics.read_bytes())

    def events(self):
        return [
            json.loads(line)
            for name in EVENT_FILES
            for line in (self.out / name).read_bytes().splitlines()
        ]

    def test_read_only_and_compatible_with_offline_projection(self):
        self.open()
        self.store.set_account("actor-privado", "operador", "resumen-privado")
        with self.store.transaction() as state:
            self.store.event(state, "ACCESO FALLIDO", "dato-privado", "actor-privado", "warn")
        with self.assertRaises(Rejected):
            self.mission.action("lector", "observador", "SAFE", 0)
        self.action("SAFE")
        batch = self.root / "lote"
        exportar(self.store, batch, "etapa3")
        db = self.root / "origen" / "mission.sqlite"
        before = db.read_bytes()
        with (
            patch.object(self.store, "read", side_effect=AssertionError),
            patch.object(self.store, "verify", side_effect=AssertionError),
            patch.object(self.mission, "action", side_effect=AssertionError),
        ):
            sample = self.sample()
        self.assertEqual(before, db.read_bytes())
        self.assertEqual(sample["schema"], "socl.metrics.v1")
        self.assertEqual(sample["sample_seq"], 1)
        self.assertEqual(sample["mission_ms"], self.store.read()["tm"]["utc"])
        self.assertEqual(
            int(datetime.fromisoformat(sample["observed_at"]).timestamp()),
            sample["values"]["heartbeat"],
        )
        self.assertEqual(
            (batch / "eventos.jsonl").read_bytes(), (self.out / "eventos.jsonl").read_bytes()
        )
        values = sample["values"]
        for key in (
            "integrity_ok",
            "integrity_known",
            "counters_complete",
            "snapshot_valid",
            "failed_logins_total",
            "rejections_total",
            "alarms_total",
            "alarm_active",
        ):
            self.assertEqual(values[key], 1, key)
        self.assertEqual(values["db_bytes"], len(before))
        self.assertGreater(values["storage_free_bytes"], 0)
        self.assertTrue(all(value >= 0 for value in values.values()))
        self.assertEqual({p.name for p in self.out.iterdir()}, {*EVENT_FILES, "metricas.json"})
        for path in self.out.iterdir():
            self.assertNotIn(b"privado", path.read_bytes())
            self.assertLessEqual(path.stat().st_size, FILE_LIMIT)

    def test_rates_use_two_clocks_and_never_divide_by_paused_time(self):
        self.open()
        first = self.sample(10)
        self.action("HEATER_FAULT")
        paused = self.sample(15)
        self.assertEqual(first["mission_ms"], paused["mission_ms"])
        self.assertEqual(paused["values"]["tm_received_delta"], 1)
        self.assertEqual(paused["values"]["tm_hz_mission"], 0.0)
        self.assertEqual(paused["values"]["tm_hz_real"], 0.2)
        self.action("STEP60")
        rates = self.sample(20)["values"]
        self.assertEqual(rates["tm_received_delta"], 30)
        self.assertEqual(rates["real_interval_ms"], 5000)
        self.assertEqual(rates["mission_interval_ms"], 60000)
        self.assertEqual(rates["tm_hz_real"], 6.0)
        self.assertEqual(rates["tm_hz_mission"], 0.5)

    def test_expected_loss_is_not_an_incident(self):
        self.open()
        self.sample(1)
        for _ in range(5):
            self.action("STEP60")
        lost = self.sample(2)["values"]
        self.assertEqual(lost["los_total"], 1)
        self.assertGreater(lost["tm_age_s"], 0)
        for key in ("link_up", "link_expected", "link_unexpected_loss", "processing_errors_total"):
            self.assertEqual(lost[key], 0)
        with patch.object(self.flight, "at", return_value={"link": "COR"}):
            self.assertEqual(self.sample(3)["values"]["link_unexpected_loss"], 1)
        self.action("NEXT_PASS")
        recovered = self.sample(4)["values"]
        self.assertEqual(recovered["link_up"], 1)
        self.assertEqual(recovered["tm_age_s"], 0)

    def test_component_failure_is_reported_after_rollback(self):
        self.open(modular=True)
        worker = self.mission.segment.workers["enlace"]
        worker.terminate()
        worker.join(timeout=3)
        with self.assertRaises(SegmentFault):
            self.action("STEP60")
        sample = self.sample()
        values = sample["values"]
        self.assertEqual(sample["run_id"], self.mission.run_id)
        self.assertEqual(values["enlace_alive"], 0)
        for key in (
            "control_alive",
            "nandu_alive",
            "motor_fault",
            "ipc_failures_total",
            "processing_errors_total",
        ):
            self.assertEqual(values[key], 1, key)
        self.assertEqual(values["tm_total"], 31)
        self.assertEqual(self.events()[-1]["kind"], "FALLO IPC")

    def test_busy_control_never_waits_for_observer_and_shutdown_is_interruptible(self):
        self.open()
        self.obs.interval = 60
        with self.store.lock, self.obs:
            self.assertTrue(self.obs.ready.wait(3))
            values = json.loads(self.metrics.read_bytes())["values"]
            self.assertEqual(values["snapshot_valid"], 0)
            self.assertEqual(values["integrity_known"], 0)
            self.assertEqual(values["integrity_ok"], 0)
        self.assertFalse(self.obs.thread.is_alive())

    def test_pending_changes_are_not_exposed(self):
        self.open()
        valid = self.sample(10)
        with self.store.transaction() as state:
            self.store.event(state, "ACCESO FALLIDO", "En curso")
            busy = self.sample(15)
            self.assertEqual(busy["values"]["snapshot_age_s"], 5)
            self.assertEqual(busy["values"]["snapshot_valid"], 0)
            self.assertEqual(busy["values"]["events_total"], valid["values"]["events_total"])
            self.assertEqual(len(self.events()), valid["values"]["events_total"])
        self.assertEqual(self.sample(20)["values"]["failed_logins_total"], 1)

    def test_unavailable_snapshot_does_not_certify_corruption(self):
        self.open()
        before = self.sample()
        with patch.object(self.obs, "_capture", side_effect=sqlite3.OperationalError("ocupado")):
            busy = self.sample(15)
        self.assertEqual(busy["mission_ms"], before["mission_ms"])
        self.assertEqual(busy["values"]["integrity_known"], 0)
        self.assertEqual(busy["values"]["snapshot_valid"], 0)
        self.assertEqual(busy["values"]["export_errors_total"], 1)
        self.assertEqual(self.sample(20)["values"]["integrity_ok"], 1)

    def test_slow_publication_does_not_hold_control_lock(self):
        self.open()
        started, release = Event(), Event()
        original = self.obs._publish

        def slow(name, payload):
            started.set()
            release.wait(timeout=3)
            original(name, payload)

        with patch.object(self.obs, "_publish", side_effect=slow), self.obs:
            try:
                self.assertTrue(started.wait(3))
                self.assertTrue(self.store.lock.acquire(blocking=False))
                try:
                    self.assertEqual(self.action("STEP60"), 1)
                finally:
                    self.store.lock.release()
            finally:
                release.set()
            self.assertTrue(self.obs.ready.wait(3))
        self.assertEqual(self.store.read()["tm"]["seq"], 61)
        self.assertFalse(self.obs.thread.is_alive())

    @patch("socl.observacion.BLOCK", 4)
    def test_bounded_replay_deduplication_and_detected_gap(self):
        self.open()
        self.sample()
        with self.store.transaction() as state:
            for _ in range(12):
                self.store.event(state, "ACCESO FALLIDO", "Prueba de acumulación")
        delayed = self.sample(15)["values"]
        self.assertEqual(delayed["events_total"], 14)
        self.assertEqual(delayed["counters_complete"], 0)
        self.assertEqual(delayed["events_missed_total"], 6)
        events = self.events()
        self.assertEqual([r["seq"] for r in events], list(range(9, 15)))
        self.assertEqual(len({r["event_id"] for r in events}), len(events))
        self.sample(20)
        final = self.sample(25)["values"]
        self.assertEqual(final["failed_logins_total"], 12)
        self.assertEqual(final["counters_complete"], 1)
        self.assertEqual(self.events(), events)
        (self.out / "eventos.jsonl").unlink()
        self.sample(30)
        self.assertEqual(self.events(), events)
        self.obs = Observador(self.mission, self.out, "etapa3")
        self.sample(35)
        self.assertEqual(self.events(), events)

    def test_failure_to_export_events_keeps_previous_file_and_retries(self):
        self.open()
        self.sample()
        old = self.events()
        self.action("PAUSE")
        original = self.obs._publish

        def deny(name, payload):
            if name == "eventos.jsonl":
                raise PermissionError("simulado")
            original(name, payload)

        with patch.object(self.obs, "_publish", side_effect=deny):
            self.sample(11)
            failed = self.sample(16)["values"]
        self.assertEqual(failed["export_errors_total"], 2)
        self.assertEqual(failed["events_pending"], 1)
        self.assertEqual(failed["export_lag_s"], 5)
        self.assertEqual(self.events(), old)
        ok = self.sample(21)["values"]
        self.assertEqual(ok["events_pending"], 0)
        self.assertEqual(ok["export_lag_s"], 0)
        self.assertEqual(len(self.events()), len(old) + 1)
        self.assertIsNone(self.mission.fault)

    def test_failed_metric_write_is_retried_without_advancing_sequence(self):
        self.open()
        self.sample()
        old = self.metrics.read_bytes()
        with patch("socl.observacion.os.fsync", side_effect=OSError("sin espacio")):
            with self.assertRaises(OSError):
                self.sample(15)
        self.assertEqual(self.metrics.read_bytes(), old)
        self.assertEqual(self.sample(20)["sample_seq"], 2)
        self.assertEqual({p.name for p in self.out.iterdir()}, {*EVENT_FILES, "metricas.json"})

    def test_thread_recovers_from_failed_metric_write(self):
        self.open()
        original = self.obs._publish

        def fail_once(name, payload):
            if name == "metricas.json" and self.obs.errors == 0:
                raise PermissionError("salida ocupada")
            original(name, payload)

        with patch.object(self.obs, "_publish", side_effect=fail_once), self.obs:
            self.assertTrue(self.obs.ready.wait(3))
        self.assertEqual(self.obs.last_error, "PermissionError")
        self.assertEqual(json.loads(self.metrics.read_bytes())["values"]["export_errors_total"], 1)
        self.assertIsNone(self.mission.fault)

    def test_output_hardlink_is_refused(self):
        self.open()
        self.out.mkdir()
        protected = self.root / "testigo"
        protected.write_bytes(b"contenido original")
        self.metrics.hardlink_to(protected)
        with self.assertRaises(OSError):
            self.sample()
        self.assertEqual(protected.read_bytes(), b"contenido original")
        self.assertEqual(self.metrics.read_bytes(), b"contenido original")

    def test_invalid_last_event_is_not_exported_or_repaired(self):
        self.open()
        self.sample()
        original = self.events()
        self.action("PAUSE")
        with self.store.db:
            self.store.db.execute("UPDATE events SET body='{}' WHERE seq=3")
        invalid = self.sample(15)["values"]
        self.assertEqual(invalid["integrity_known"], 1)
        self.assertEqual(invalid["integrity_ok"], 0)
        self.assertEqual(invalid["snapshot_valid"], 0)
        self.assertEqual(self.events(), original)
        self.assertEqual(self.sample(20)["values"]["snapshot_valid"], 0)
        self.assertFalse(self.store.compromised)
        self.assertIsNone(self.mission.fault)
        self.assertEqual(
            self.store.db.execute("SELECT body FROM events WHERE seq=3").fetchone()[0], "{}"
        )
