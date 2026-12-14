"""Fronteras de la etapa 4. Las pruebas unitarias no necesitan WSL ni servicios."""

import json
import secrets
import time
import unittest
from contextlib import closing
from pathlib import Path
from unittest.mock import patch

from integraciones.laboratorio import puente, recibir
from socl.archive import Archive
from socl.integraciones import status
from socl.mission import Mission
from socl.observacion import Observador
from socl.paquete import PACKET_SIZE, decode_tm
from socl.web import make_app
from tests.temporales import TemporaryDirectory
from tests.test_referencia import TMP

ROOT = Path(__file__).resolve().parents[1]


class ChannelTests(unittest.TestCase):
    def setUp(self):
        TMP.mkdir(parents=True, exist_ok=True)
        self.folder = Path(self.enterContext(TemporaryDirectory(dir=TMP)))
        self.key = secrets.token_bytes(32)
        self.sample = json.loads((ROOT / "integraciones/zabbix/metricas-prueba.json").read_bytes())
        self.now = self.sample["values"]["heartbeat"]
        row = json.loads((ROOT / "integraciones/wazuh/logtest.jsonl").read_bytes().splitlines()[0])
        self.doc = dict(
            schema="socl.delivery.v1",
            serial=self.now * 10**9,
            archive_id=self.sample["archive_id"],
            metrics=self.sample,
            events=[row],
            yamcs={"available": True},
        )

    def send(self):
        return recibir.receive(self.folder, self.key, recibir.seal(self.key, self.doc), self.now)

    def test_authenticated_receipt_and_replayed_delivery(self):
        receipt = self.send()
        self.assertEqual(recibir.verify(self.key, receipt, b"acuse")["events"], 1)
        with self.assertRaises(ValueError):
            recibir.verify(self.key, receipt)
        with self.assertRaises(ValueError):
            self.send()
        self.doc["serial"] += 1
        self.send()
        self.assertEqual(len((self.folder / "wazuh.jsonl").read_bytes().splitlines()), 1)

    def test_tamper_wrong_key_and_stale(self):
        payload = recibir.seal(self.key, self.doc)
        for data in (payload[:-1] + b"x", recibir.seal(secrets.token_bytes(32), self.doc)):
            with self.assertRaises(ValueError):
                recibir.receive(self.folder, self.key, data, self.now)
        with self.assertRaises(ValueError):
            recibir.receive(self.folder, self.key, payload, self.now + 61)
        self.assertEqual(list(self.folder.iterdir()), [])

    def test_different_origin_never_mixes(self):
        self.send()
        self.doc["serial"] += 1
        self.doc["archive_id"] = "0" * 32
        with self.assertRaises(ValueError):
            self.send()

    def test_alert_deduplication_and_los(self):
        state = {}

        def tick(i, **changes):
            self.sample["sample_seq"] = i
            self.sample["values"].update(changes)
            return [r["socl_signal"] for r in recibir.health(state, self.sample)]

        for i in range(1, 8):
            self.assertEqual(tick(i, link_expected=0, link_up=0), [])
        self.assertEqual(tick(8, integrity_known=1, integrity_ok=0), ["INTEGRITY_FAILED"])
        self.assertEqual(tick(9), [])
        self.assertEqual(tick(10, integrity_ok=1, enlace_alive=0), [])
        self.assertEqual(tick(10), [])
        self.assertEqual(tick(11), [])
        self.assertEqual(tick(12), ["PROCESS_DOWN"])
        self.assertEqual(tick(13, link_expected=1, link_unexpected_loss=1, enlace_alive=1), [])
        self.assertEqual(tick(14), [])
        self.assertEqual(tick(15), ["LINK_UNEXPECTED"])
        self.assertEqual(tick(16), [])

    def test_status_restricts_origin_time_and_fields(self):
        path = self.folder / "estado.json"
        data = dict(
            archive_id="a",
            run_id="b",
            observed_at=int(time.time() * 1000),
            sample_seq=9,
            yamcs=dict(available=True, connected=True, last_seq=31, url="invalid", token="private"),
        )
        path.write_bytes(recibir.encode(data))
        self.assertNotIn("yamcs", status("a", "c", path))
        public = status("a", "b", path)
        self.assertTrue(public["yamcs"]["available"])
        self.assertNotIn("private", str(public))
        self.assertNotIn("url", public["yamcs"])
        path.write_bytes(recibir.encode(data | {"observed_at": 0}))
        self.assertNotIn("yamcs", status("a", "b", path))

    def test_only_unconfirmed_packets_and_no_mission_writes(self):
        output = self.folder / "observacion"
        with closing(Mission(Archive(self.folder / "mission"))) as m:
            before = m.store.read()
            obs = Observador(m, output, "etapa4", publish_tm=True)
            obs._packets(before)
            obs._packets(before)
            with patch.object(puente.servidor, "entregar", return_value=1) as delivery:
                self.assertEqual(puente.engineering(output, obs.archive_id, 31, 30), 1)
                self.assertEqual(puente.engineering(output, obs.archive_id, 31, 31), 0)
                self.assertEqual(delivery.call_count, 1)
                packet = delivery.call_args.args[0]
                self.assertEqual(len(packet), PACKET_SIZE)
                self.assertEqual(decode_tm(packet)["seq"], 31)
                with self.assertRaises(ValueError):
                    puente.engineering(output, obs.archive_id, 31, 32)
            self.assertEqual(before, m.store.read())
            m.store.verify()

    def test_panel_is_authenticated_and_get_only(self):
        with closing(Mission(Archive(self.folder / "mission"))) as m:
            app = make_app(m)
            client = app.test_client()
            response = client.get("/api/integrations", base_url="http://127.0.0.1:8765")
            self.assertEqual(response.status_code, 401)
            endpoint = next(
                rule for rule in app.url_map.iter_rules() if rule.rule == "/api/integrations"
            )
            self.assertNotIn("POST", endpoint.methods)
