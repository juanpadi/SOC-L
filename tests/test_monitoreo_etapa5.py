"""Fronteras y fallos sintéticos de observación, sin red ni cuentas del laboratorio."""

import json
import os
import unittest
from datetime import UTC, datetime
from pathlib import Path
from unittest.mock import patch

from integraciones.laboratorio import recibir
from integraciones.wazuh import indice
from integraciones.zabbix import monitor, plantilla, sonda_identidad, vigilancia
from socl.ubicacion import en_unidad_local
from tests.temporales import TemporaryDirectory

ROOT = Path(__file__).resolve().parents[1]


def instant(t):
    return datetime.fromtimestamp(t, UTC).isoformat(timespec="milliseconds").replace("+00:00", "Z")


class Supervisar(unittest.TestCase):
    def setUp(self):
        temp = ROOT / ".local" / "tmp"
        self.assertTrue(en_unidad_local(temp))
        self.assertEqual(temp.resolve(), temp)
        temp.mkdir(parents=True, exist_ok=True)
        self.path = Path(self.enterContext(TemporaryDirectory(dir=temp)))
        self.sample = json.loads((ROOT / "integraciones/zabbix/metricas-prueba.json").read_bytes())
        self.now = self.sample["values"]["heartbeat"]
        self.state = {}

    def tick(self, seq, **v):
        self.sample["sample_seq"] = seq
        self.sample["values"].update(v)
        return [row["socl_signal"] for row in recibir.health(self.state, self.sample)]

    def test_distinct_samples_same_component_and_recovery(self):
        for i in range(1, 7):
            self.assertEqual(self.tick(i, nandu_alive=i % 2, enlace_alive=1 - i % 2), [])
        self.assertEqual(self.tick(8, nandu_alive=1, enlace_alive=0), [])
        self.assertEqual(self.tick(9), [])
        self.assertEqual(self.tick(10), ["PROCESS_DOWN"])
        self.assertEqual(self.tick(11), [])
        for i in (16, 17, 18):
            self.assertEqual(self.tick(i), [])  # El salto no rearma un aviso activo.
        self.assertEqual(self.tick(19, enlace_alive=1), [])
        self.assertEqual(self.tick(20, motor_fault=1), [])
        self.assertEqual(self.tick(21), [])
        self.assertEqual(self.tick(22), ["PROCESS_DOWN"])

    def test_dependency_is_not_link_loss(self):
        for i in (1, 2, 3, 4):
            got = self.tick(i, nandu_alive=0, link_expected=1, link_up=0, link_unexpected_loss=1)
            self.assertEqual(got, ["PROCESS_DOWN"] if i == 3 else [])
        for i in (5, 6, 7, 8):
            got = self.tick(i, nandu_alive=1, integrity_ok=0)
            self.assertEqual(got, ["INTEGRITY_FAILED"] if i == 5 else [])
        for i in (9, 10, 11, 12):
            got = self.tick(i, integrity_ok=1)
            self.assertEqual(got, ["LINK_UNEXPECTED"] if i == 11 else [])
        for i in (13, 14, 15, 16):
            self.assertEqual(self.tick(i, link_expected=0), [])

    def login(self, offset, actor="a", action="LOGIN_ERROR", when=None):
        row = dict(idp_action=action, observed_at=instant(self.now + offset))
        if actor:
            row.update(actor_ref=actor * 32)
        recibir.identity_signal(self.state, row, self.now + (offset if when is None else when))
        return row.get("socl_signal")

    def test_identity_correlates_only_same_known_actor_with_quiet_period(self):
        for t in range(4):
            self.assertIsNone(self.login(t))
            self.assertIsNone(self.login(t, "b"))
            self.assertIsNone(self.login(t, None))
        self.assertEqual(self.login(120), "IDP_AUTH_BURST")
        self.assertIsNone(self.login(121, "b"))
        for t in range(122, 130):
            self.assertIsNone(self.login(t))
        for t in range(420, 424):
            self.assertIsNone(self.login(t))
        self.assertEqual(self.login(424), "IDP_AUTH_BURST")

    def test_identity_rejects_historical_noise_and_clears_on_success(self):
        for t in range(5):
            self.assertIsNone(self.login(t, when=130))
            self.assertIsNone(self.login(t, when=-30))
            self.assertIsNone(self.login(t, None))
        for t in range(4):
            self.assertIsNone(self.login(t))
        self.assertIsNone(self.login(5, action="LOGIN"))
        self.assertIsNone(self.login(6))

    def test_duplicate_input_never_increments_window(self):
        key = b"x" * 32
        event = dict(
            socl_stream="socl.keycloak.v1",
            idp_realm="socl",
            actor_ref="a" * 32,
            idp_action="LOGIN_ERROR",
            observed_at=instant(self.now),
            event_id="0" * 32,
        )

        def submit(serial, events):
            payload = dict(
                schema="socl.keycloak.delivery.v1",
                serial=self.now * 10**9 + serial,
                checked_at=self.now * 1000,
                ready=True,
                events=events,
            )
            data = recibir.seal(key, payload, b"identidad")
            return recibir.receive_identity(self.path, key, data, self.now)

        submit(1, [event] * 8)
        submit(2, [event] + [dict(event, event_id=str(i) * 32) for i in range(1, 5)])
        rows = [json.loads(line) for line in (self.path / "wazuh.jsonl").read_bytes().splitlines()]
        self.assertEqual(len(rows), 5)
        self.assertEqual([r.get("socl_signal") for r in rows], [None] * 4 + ["IDP_AUTH_BURST"])
        with self.assertRaises(ValueError):
            submit(3, [dict(event, socl_signal="IDP_AUTH_BURST")])

    def test_pipeline_upgrade_is_idempotent_and_keeps_other_processors(self):
        original = dict(
            processors=[{"json": {}}, {"date_index_name": {}}], on_failure=[{"drop": {}}]
        )
        new = indice.pipeline(original)
        self.assertEqual(indice.pipeline(new), new)
        self.assertEqual(new["processors"][:-1], original["processors"])
        self.assertEqual(new["on_failure"], original["on_failure"])
        self.assertEqual(indice.TIPOS["110722"], ("identidad", "evento"))
        self.assertEqual(indice.TIPOS["110717"], ("mision", "revisar"))
        self.assertEqual(indice.TIPOS["110713"], ("infraestructura", "investigar"))
        with self.assertRaises(ValueError):
            indice.pipeline({"processors": []})

    def test_stalled_collector_and_publication_age(self):
        for module, key in ((monitor, "SOURCE"), (monitor, "STATE"), (sonda_identidad, "STATE")):
            self.enterContext(patch.object(module, key, self.path))
        self.enterContext(patch.object(monitor, "send"))
        self.enterContext(patch.object(sonda_identidad, "SUMMARY", self.path / "diag"))

        def probe(k, delta=0):
            return sonda_identidad.probe("socl." + k, self.now + delta)

        def stamp(dt):
            for f in ("sondas", "entrada", "yamcs", "diag"):
                os.utime(self.path / f, (self.now + dt,) * 2)

        (self.path / "metricas.json").write_bytes(recibir.encode(self.sample))
        (self.path / "yamcs.json").write_bytes(recibir.encode({"available": True}))
        (self.path / "diag").write_bytes(
            recibir.encode({"wazuh": {"connected": True}, "checked_at": self.now * 1000})
        )
        os.utime(self.path / "yamcs.json", (self.now,) * 2)
        self.assertEqual(probe("monitor"), 0)
        self.assertEqual(probe("demora"), -1)
        cursor, _ = monitor.poll(self.now, None)
        stamp(0)
        for name in ("monitor", "puente", "entrada", "yamcs", "wazuh"):
            self.assertEqual(probe(name), 1, name)
        self.assertEqual(probe("demora", 10), 10)
        self.assertEqual(probe("monitor", 16), 0)
        self.assertEqual(probe("entrada", 16), 2)
        self.assertEqual(probe("wazuh", 46), 2)
        monitor.poll(self.now + 70, cursor)
        stamp(70)
        self.assertEqual(probe("monitor", 70), 1)
        self.assertEqual(probe("puente", 70), 0)
        self.assertEqual(probe("entrada", 70), 0)
        self.assertEqual(probe("yamcs", 70), 2)
        self.assertEqual(probe("demora", 70), 70)

    def test_exact_agent_allowlist_and_distinct_trigger_domains(self):
        lines = vigilancia.agent_lines().splitlines()
        self.assertEqual(lines[-1], "DenyKey=*")
        self.assertFalse(any("*" in line for line in lines[:-1]))
        self.assertEqual(
            {line.split("=")[1] for line in lines if line.startswith("AllowKey=")},
            set(vigilancia.WATCH),
        )
        names = [name for name, _, _ in vigilancia.rules()]
        self.assertEqual(len(names), len(set(names)))
        for label, _, expr in vigilancia.rules():
            self.assertIn("agent.ping", expr)
            if "Dashboard" in label:
                self.assertIn("net.tcp.listen[9200]", expr)
            if "Keycloak" in label:
                self.assertIn("socl.monitor", expr)
                self.assertIn("socl.puente", expr)
        rules = plantilla.template()["zabbix_export"]["triggers"]
        by_domain = {r["tags"][0]["value"] for r in rules}
        self.assertEqual(by_domain, {"infraestructura", "mision", "observacion", "integridad"})
        link = next(r for r in rules if r["tags"][0]["value"] == "mision")
        for field in (
            "link_expected",
            "link_unexpected_loss",
            "enlace_alive",
            "nandu_alive",
            "motor_fault",
        ):
            self.assertIn(field, link["expression"])
