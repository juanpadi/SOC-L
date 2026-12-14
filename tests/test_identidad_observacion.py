"""Canal de identidad sin servicios reales, archivos personales ni datos del anfitrión."""

import os
import re
import secrets
import unittest
import xml.etree.ElementTree as ET
from pathlib import Path
from unittest.mock import patch

from integraciones.laboratorio import identidad, recibir
from integraciones.zabbix import monitor, sonda_identidad
from socl.ubicacion import en_unidad_local
from tests.temporales import TemporaryDirectory

ROOT = Path(__file__).resolve().parents[1]


def event(action="LOGIN", realm="socl", logger="org.keycloak.events"):
    return recibir.encode(
        {
            "timestamp": "2026-12-13T01:40:32.123-03:00",
            "loggerName": logger,
            "message": (
                f'type="{action}", realmId="id", realmName="{realm}", '
                'clientId="simulado", userId="00000000-0000-0000-0000-000000000001", '
                'ipAddress="127.0.0.1", username="no reenviar", code_id="sensible"'
            ),
        }
    )


class IdentityMonitor(unittest.TestCase):
    def setUp(self):
        temp = ROOT / ".local" / "tmp"
        self.assertTrue(en_unidad_local(temp))
        self.assertEqual(temp.resolve(), temp)
        temp.mkdir(parents=True, exist_ok=True)
        self.base = Path(self.enterContext(TemporaryDirectory(dir=temp)))
        self.key = secrets.token_bytes(32)
        self.log = self.base / "keycloak.log"
        self.cursor = self.base / "eventos-identidad.json"
        self.enterContext(patch.object(identidad, "LOG", self.log))
        self.enterContext(patch.object(identidad, "CURSOR", self.cursor))
        self.enterContext(patch.object(identidad, "BASE", self.base))
        self.enterContext(patch.object(monitor, "SOURCE", self.base))
        self.enterContext(patch.object(monitor, "STATE", self.base))

    def test_minimized_projection_and_realm_boundary(self):
        def project(line):
            return identidad.project(line, self.key, "muestra", 0)

        row = project(event())
        self.assertEqual(row["idp_action"], "LOGIN")
        self.assertEqual(row["observed_at"], "2026-12-13T04:40:32.123Z")
        self.assertRegex(row["actor_ref"], "^[a-f0-9]{32}$")
        for value in ("no reenviar", "127.0.0.1", "sensible", "00000000-", "simulado", "code_id"):
            self.assertNotIn(value, str(row))
        self.assertIsNone(project(event(realm="master")))
        self.assertIsNone(project(event(logger="local")))
        self.assertIsNone(project(event(action="REFRESH_TOKEN")))
        self.assertNotIn(
            "actor_ref",
            project(event("LOGIN_ERROR").replace(b"00000000-0000-0000-0000-000000000001", b"null")),
        )
        self.assertIsNone(project(event(realm="otro") + b"\n"))
        other = identidad.project(event(), secrets.token_bytes(32), "muestra", 0)
        self.assertNotEqual(row["actor_ref"], other["actor_ref"])

    def test_cursor_only_after_ack_and_rotation(self):
        (self.base / "canal.key").write_bytes(self.key)
        self.log.write_bytes(event() + event("LOGOUT")[:-1])
        calls = []

        def sender(doc, *, identity):
            self.assertTrue(identity)
            calls.append(doc)
            if len(calls) == 1:
                raise OSError("sin acuse")
            return {"accepted": len(doc["events"])}

        with patch.object(identidad, "ready", return_value=True):
            with self.assertRaises(OSError):
                identidad.poll(sender)
            self.assertFalse(self.cursor.exists())
            self.assertEqual(identidad.poll(sender)["accepted"], 1)
            self.assertEqual(calls[0]["events"], calls[1]["events"])
            self.assertEqual(identidad.poll(sender)["accepted"], 0)
            with self.log.open("ab") as f:
                f.write(b"\n")
            self.log.rename(self.log.with_suffix(".log.1"))
            self.log.write_bytes(event("LOGIN_ERROR"))
            self.assertEqual(identidad.poll(sender)["accepted"], 2)
            self.assertEqual(
                [e["idp_action"] for e in calls[-1]["events"]], ["LOGOUT", "LOGIN_ERROR"]
            )
            self.assertEqual(identidad.poll(sender)["accepted"], 0)

    def test_dedup_limit_incomplete_headers_and_linked_log(self):
        self.log.write_bytes(b"invalid\n" + event() * (recibir.IDP_MAX + 1))
        first, marks, count = identidad.read_events(self.key, {})
        self.assertEqual(len(first), recibir.IDP_MAX)
        self.assertEqual(len({e["event_id"] for e in first}), len(first))
        self.assertEqual(count, 1)
        second, _, _ = identidad.read_events(self.key, marks)
        self.assertEqual(len(second), 1)
        os.link(self.log, self.base / "alias")
        with self.assertRaises(ValueError):
            identidad.read_events(self.key, marks)

    def test_oversize_line_consumed_without_processing_fragments(self):
        self.log.write_bytes(b"x" * 1_100_000 + event() + event("LOGOUT"))
        rows, cursor, invalid = identidad.read_events(self.key, {})
        self.assertEqual((rows, invalid), ([], 1))
        rows, _, invalid = identidad.read_events(self.key, cursor)
        self.assertEqual(invalid, 0)
        self.assertEqual([row["idp_action"] for row in rows], ["LOGOUT"])

    def test_separate_channel_validity_and_receipt(self):
        now = 1797135500
        row = identidad.project(event(), self.key, "muestra", 0)
        payload = {
            "schema": "socl.keycloak.delivery.v1",
            "ready": True,
            "checked_at": now * 1000,
            "serial": now * 10**9,
            "events": [row],
        }

        def deliver(doc=payload, when=now, direction=b"identidad"):
            return recibir.receive_identity(
                self.base, self.key, recibir.seal(self.key, doc, direction), when
            )

        for doc in (
            payload | {"ready": 1},
            payload | {"events": [row | {"username": "no reenviar"}]},
            payload | {"events": [row | {"idp_realm": "master"}]},
            payload | {"events": [row | {"idp_action": "otro"}]},
            payload | {"checked_at": (now - 40) * 1000},
        ):
            with self.assertRaises(ValueError):
                deliver(doc)
        with self.assertRaises(ValueError):
            deliver(direction=b"entrada")
        with self.assertRaises(ValueError):
            deliver(when=now + 31)
        self.assertEqual(list(self.base.iterdir()), [])
        receipt = deliver()
        self.assertEqual(recibir.verify(self.key, receipt, b"acuse-identidad")["accepted"], 1)
        with self.assertRaises(ValueError):
            recibir.verify(self.key, receipt, b"acuse")
        with self.assertRaises(ValueError):
            deliver()
        repeat = deliver(payload | {"serial": payload["serial"] + 1})
        self.assertEqual(recibir.verify(self.key, repeat, b"acuse-identidad")["accepted"], 0)
        self.assertEqual((self.base / "wazuh.jsonl").read_bytes(), recibir.encode(row))
        self.assertFalse((self.base / ".cursor").exists())
        self.assertFalse((self.base / "metricas.json").exists())

    def test_ready_only_from_explicit_response(self):
        target = identidad.http.client
        with patch.object(target, "HTTPConnection") as client:
            response = client.return_value.getresponse.return_value
            response.status = 200
            response.headers.get_content_type.return_value = "application/json"
            response.read.return_value = b'{"status":"UP"}'
            self.assertTrue(identidad.ready())
            client.assert_called_once_with("127.0.0.4", 19082, timeout=1)
            response.status = 302
            self.assertFalse(identidad.ready())
            response.status = 200
            for body in (b"", b'{"status":"DOWN"}', b'{"status":"UP"}' + b" " * 32768):
                response.read.return_value = body
                self.assertFalse(identidad.ready())
            client.side_effect = OSError()
            self.assertFalse(identidad.ready())

    def test_three_zabbix_values_without_mission(self):
        path = self.base / "keycloak.json"
        for ready, age, expected in ((True, 5, 1), (False, 2, 0), (False, 50, 2), (1, 0, 2)):
            path.write_bytes(
                recibir.encode(
                    dict(schema="socl.keycloak.health.v1", checked_at=100_000, ready=ready)
                )
            )
            monitor.poll(100 + age, None)
            self.assertEqual(monitor.read(self.base / "keycloak"), expected)

    def test_wazuh_rule_coverage(self):
        tree = ET.parse(ROOT / "integraciones" / "wazuh" / "reglas_identidad.xml")
        rules = tree.findall("rule")
        self.assertEqual(rules[0].get("level"), "0")
        for action in recibir.IDP_ACTIONS:
            matches = [
                rule.get("id")
                for rule in rules[1:]
                if re.fullmatch(rule.findtext("field[@name='idp_action']"), action)
            ]
            self.assertEqual(len(matches), 1)

    def test_stale_monitor_output_is_not_an_outage_or_a_success(self):
        path = self.base / "keycloak"
        self.assertEqual(sonda_identidad.valor(path, 0), 2)
        for row, expected in ((b"1\n", 1), (b"0\n", 0), (b"2\n", 2), (b"1\n0", 2)):
            path.write_bytes(row)
            t = path.stat().st_mtime
            self.assertEqual(sonda_identidad.valor(path, t), expected)
            self.assertEqual(sonda_identidad.valor(path, t + 16), 2)
            self.assertEqual(sonda_identidad.valor(path, t - 10), 2)
