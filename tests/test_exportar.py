"""Exportación de ejercicios descartables en la unidad del proyecto, sin servidor ni consumidores externos."""

import hashlib
import json
import sqlite3
import unittest
from datetime import UTC, datetime
from pathlib import Path
from unittest.mock import patch

from socl.archive import Archive, IntegrityFault
from socl.exportar import exportar
from socl.mission import Mission, Rejected
from socl.ubicacion import en_unidad_local
from tests.temporales import TemporaryDirectory

TMP = Path(__file__).resolve().parents[1] / ".local" / "tmp"


def read_json(path):
    return json.loads(path.read_text(encoding="utf-8"))


def read_events(folder):
    lines = (folder / "eventos.jsonl").read_bytes().splitlines()
    return [json.loads(line) for line in lines]


class ExportTests(unittest.TestCase):
    def setUp(self):
        self.assertTrue(en_unidad_local(TMP))
        self.assertEqual(TMP.resolve(), TMP)
        TMP.mkdir(parents=True, exist_ok=True)
        tmp = TemporaryDirectory(dir=TMP, prefix="exportar-")
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.dest = self.root / "exportaciones" / "uno"
        self.store = Archive(self.root / "origen")
        self.mission = Mission(self.store)
        self.addCleanup(self.mission.close)

    def append_event(self, kind, **extra):
        with self.store.transaction() as state:
            row = dict(
                utc=state["epoch"] + state["t"] * 1000,
                real="2026-12-12T18:03:09+00:00",
                kind=kind,
                actor="persona-privada",
                severity="warn",
                detail="texto-privado\nTC C77777 · TM #4321 · no_contact",
            )
            row.update(extra)
            self.store.append(state, "events", row)

    def test_batch_is_complete_versioned_and_read_only(self):
        self.store.set_account("persona-privada", "operador", "resumen-privado")
        self.append_event("ACCESO FALLIDO")
        self.append_event("RECHAZO")
        self.append_event("SEGMENTO", run_id="ab" * 16)
        self.append_event("FALLO IPC", severity="critical")
        self.append_event("TC FALLIDO", tc_id="C00005", tm_seq=31)
        before = self.store.read()
        db_path = self.root / "origen" / "mission.sqlite"
        original = db_path.read_bytes()
        manifest = exportar(self.store, self.dest, "principal")
        self.assertEqual(self.store.read(), before)
        self.assertEqual(db_path.read_bytes(), original)
        self.assertEqual(manifest, read_json(self.dest / "manifiesto.json"))
        self.assertEqual(manifest["schema"], "socl.export.v1")
        self.assertEqual(manifest["tm_count"], 31)
        self.assertEqual(manifest["event_count"], before["heads"]["events"][0])
        self.assertEqual(set(manifest["files"]), {"eventos.jsonl", "metricas.json"})
        self.assertEqual(
            {file.name for file in self.dest.iterdir()},
            {"eventos.jsonl", "metricas.json", "manifiesto.json"},
        )
        for name, item in manifest["files"].items():
            payload = (self.dest / name).read_bytes()
            self.assertEqual(len(payload), item["bytes"])
            self.assertEqual(hashlib.sha256(payload).hexdigest(), item["sha256"])
            self.assertTrue(payload.endswith(b"\n"))
            self.assertNotIn(b"\r", payload)
        metrics = read_json(self.dest / "metricas.json")
        self.assertEqual(metrics["schema"], "socl.metrics.v1")
        for field in ("observed_at", "mission_ms", "archive_id", "exercise"):
            self.assertEqual(metrics[field], manifest[field])
        self.assertEqual(datetime.fromisoformat(metrics["observed_at"]).tzinfo, UTC)
        values = metrics["values"]
        self.assertEqual(values["events_total"], manifest["event_count"])
        self.assertEqual(values["tm_total"], manifest["tm_count"])
        self.assertEqual(values["db_bytes"], len(original))
        self.assertGreater(values["storage_free_bytes"], 0)
        for field in (
            "failed_logins_total",
            "rejections_total",
            "command_failures_total",
            "ipc_failures_total",
            "link_up",
            "integrity_ok",
        ):
            self.assertEqual(values[field], 1, field)
        self.assertEqual(values["tm_age_s"], 0)
        self.assertEqual(values["alarm_active"], 0)
        self.assertEqual(values["unknown_events_total"], 0)
        rows = read_events(self.dest)
        self.assertEqual([r["seq"] for r in rows], list(range(1, manifest["event_count"] + 1)))
        self.assertTrue(all(r["schema"] == "socl.audit.v1" and r["exercise"] for r in rows))
        self.assertEqual(rows[-3]["run_id"], "ab" * 16)
        self.assertEqual(rows[-2]["category"], "ipc")
        self.assertEqual(rows[-2]["severity"], "critical")
        self.assertEqual(rows[-1]["outcome"], "failed")
        self.assertEqual(rows[-1]["tc_id"], "C00005")
        self.assertEqual(rows[-1]["tm_seq"], 31)
        self.assertEqual(rows[-1]["observed_at"], "2026-12-12T18:03:09Z")
        self.assertEqual(rows[-1]["mission_ms"], before["tm"]["utc"])
        self.assertEqual(rows[-4]["reason"], "unknown")
        batch = b"".join(p.read_bytes() for p in self.dest.iterdir())
        for secret in (
            b"persona-privada",
            b"resumen-privado",
            b"texto-privado",
            b"C77777",
            b'"detail"',
            b'"actor"',
            b'"accounts"',
            self.store.key.hex().encode(),
            before["roster"].encode(),
            before["heads"]["events"][1].encode(),
        ):
            self.assertNotIn(secret, batch)

    def test_explicit_codes_only_and_scalar_fields(self):
        codes = ["role", "revision", "catalog", "no_contact", "interlock", "stopped", "csrf"]
        for reason in codes:
            self.append_event("RECHAZO", reason=reason)
        self.append_event(
            "RECHAZO", reason="privado", run_id="x" * 32, tc_id="C23456\n", tm_seq=True
        )
        self.append_event("tipo-privado", severity="secreto", token="secreto")
        exportar(self.store, self.dest, "prueba")
        rows = read_events(self.dest)
        reasons = [r["reason"] for r in rows if r["kind"] == "RECHAZO"]
        self.assertEqual(reasons, [*codes, "unknown"])
        for key in ("run_id", "tc_id", "tm_seq"):
            self.assertNotIn(key, rows[-2])
        self.assertEqual(rows[-1]["kind"], "UNKNOWN")
        self.assertEqual(rows[-1]["severity"], "unknown")
        self.assertEqual(rows[-1]["category"], "unknown")
        self.assertNotIn("privado", json.dumps(rows))
        self.assertNotIn("secreto", json.dumps(rows))
        self.assertFalse(any(isinstance(x, (list, dict)) for r in rows for x in r.values()))
        metrics = read_json(self.dest / "metricas.json")
        self.assertEqual(metrics["values"]["unknown_events_total"], 1)

    def test_repeatable_ids_distinguish_scenarios_and_actors(self):
        self.append_event("ACCESO")
        self.append_event("SALIDA")
        other = self.dest.with_name("dos")
        branch = self.dest.with_name("tres")
        exportar(self.store, self.dest, "etapa2")
        exportar(self.store, other, "ETAPA2")
        exportar(self.store, branch, "restaurada")
        events = read_events(self.dest)
        self.assertEqual(events, read_events(other))
        self.assertEqual(events[-2]["actor_ref"], events[-1]["actor_ref"])
        self.assertNotEqual(events[0]["actor_ref"], events[-1]["actor_ref"])
        self.assertEqual(len({r["event_id"] for r in events}), len(events))
        for key in ("archive_id", "event_id", "actor_ref"):
            self.assertNotEqual(events[-1][key], read_events(branch)[-1][key])

    def test_all_events_including_those_outside_console_limit(self):
        with self.store.transaction() as state:
            for _ in range(2001):
                self.store.event(state, "RELOJ", "Prueba de orden")
        manifest = exportar(self.store, self.dest, "largo")
        rows = read_events(self.dest)
        self.assertEqual(len(rows), manifest["event_count"])
        self.assertGreater(len(rows), 2000)
        self.assertEqual(rows[0]["kind"], "INICIO")
        self.assertEqual(rows[-1]["seq"], len(rows))

    def test_contact_loss_uses_last_received_tm_and_keeps_alarm(self):
        for code in ["HEATER_FAULT", *(["STEP60"] * 5)]:
            self.mission.action("operador", "operador", code, self.store.read()["rev"])
        state = self.store.read()
        exportar(self.store, self.dest, "prueba")
        metrics = read_json(self.dest / "metricas.json")
        values = metrics["values"]
        self.assertEqual(values["link_up"], 0)
        self.assertEqual(values["alarm_active"], 1)
        self.assertGreater(values["tm_age_s"], 0)
        self.assertEqual(metrics["mission_ms"] - state["tm"]["utc"], 1000 * values["tm_age_s"])

    def test_real_decisions_and_command_confirmation_are_correlated(self):
        with self.assertRaises(Rejected):
            self.mission.action("lector", "observador", "SAFE", 0)
        rev = self.mission.action("turno", "operador", "SAFE", 0)
        for _ in range(5):
            rev = self.mission.action("turno", "operador", "STEP60", rev)
        with self.assertRaises(Rejected):
            self.mission.action("turno", "operador", "NOMINAL", rev)
        exportar(self.store, self.dest, "etapa2")
        rows = read_events(self.dest)
        denials = [r["reason"] for r in rows if r["kind"] == "RECHAZO"]
        self.assertEqual(denials, ["role", "no_contact"])
        accepted, verified = [r for r in rows if r["category"] == "command"]
        self.assertEqual(accepted["tc_id"], verified["tc_id"])
        self.assertEqual(verified["outcome"], "verified")
        self.assertEqual(verified["tm_seq"], 32)

    def test_existing_destination_stays_intact(self):
        self.dest.mkdir(parents=True)
        with self.assertRaises(FileExistsError):
            exportar(self.store, self.dest, "prueba")
        self.assertEqual(list(self.dest.iterdir()), [])
        other = self.dest.with_name("archivo")
        other.write_bytes(b"original")
        with self.assertRaises(FileExistsError):
            exportar(self.store, other, "prueba")
        self.assertEqual(other.read_bytes(), b"original")

    def test_interrupted_write_does_not_publish_partial_batch(self):
        with patch("socl.exportar.os.fsync", side_effect=[None, OSError("sin espacio")]):
            with self.assertRaisesRegex(OSError, "sin espacio"):
                exportar(self.store, self.dest, "prueba")
        self.assertEqual(list(self.dest.parent.iterdir()), [])
        self.assertFalse(self.store.db.in_transaction)
        self.store.verify()

    def test_another_publisher_wins_the_race(self):
        rename = Path.rename

        def concurrent_publish(stage, dest):
            # El lote debe aparecer completo en un único cambio de nombre.
            self.assertEqual(dest, self.dest)
            self.assertFalse(dest.exists())
            self.assertEqual(
                {file.name for file in stage.iterdir()},
                {"eventos.jsonl", "metricas.json", "manifiesto.json"},
            )
            dest.mkdir()
            (dest / "primero").write_bytes(b"original")
            return rename(stage, dest)

        with patch.object(Path, "rename", concurrent_publish), self.assertRaises(OSError):
            exportar(self.store, self.dest, "prueba")
        self.assertEqual(list(self.dest.parent.iterdir()), [self.dest])
        self.assertEqual((self.dest / "primero").read_bytes(), b"original")
        self.assertFalse((self.dest / "manifiesto.json").exists())

    def test_event_without_timezone_cannot_mix_the_two_clocks(self):
        self.append_event("RECHAZO", real="2026-12-12T18:03:09")
        with self.assertRaises(IntegrityFault):
            exportar(self.store, self.dest, "prueba")
        self.assertFalse(self.dest.exists())

    def test_uncommitted_data_is_never_exported_or_rolled_back(self):
        with self.store.transaction() as state:
            self.store.event(state, "RELOJ", "Sin confirmar")
            with self.assertRaises(sqlite3.OperationalError):
                exportar(self.store, self.dest, "prueba")
            self.assertTrue(self.store.db.in_transaction)
            self.assertFalse(self.dest.exists())
        self.store.verify()

    def test_corrupt_source_refuses_publication(self):
        with self.store.db:
            self.store.db.execute("UPDATE events SET body='{}' WHERE seq=1")
        with self.assertRaises(IntegrityFault):
            exportar(self.store, self.dest, "prueba")
        self.assertTrue(self.store.compromised)
        self.assertEqual(list(self.dest.parent.iterdir()), [])
