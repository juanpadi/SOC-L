"""Contratos defensivos y entrega TCP a un receptor efímero. Sin productos instalados."""

import json
import re
import struct
import unittest
import xml.etree.ElementTree as ET
from contextlib import contextmanager
from datetime import datetime
from pathlib import Path
from socketserver import StreamRequestHandler, TCPServer
from threading import Thread
from unittest.mock import patch

from integraciones import conectores as bridge
from integraciones.zabbix import plantilla
from socl.ubicacion import en_unidad_local
from tests.temporales import TemporaryDirectory

BASE = Path(__file__).resolve().parents[1]
W = BASE / "integraciones" / "wazuh"
Z = BASE / "integraciones" / "zabbix"
GOOD = {"response": "success", "info": "processed: 1; failed: 0; total: 1; seconds spent: 0.001"}


@contextmanager
def receiver(response=GOOD):
    requests = []

    class Receiver(StreamRequestHandler):
        def handle(self):
            self.connection.settimeout(2)
            magic, size, reserved = struct.unpack("<5sII", self.rfile.read(13))
            payload = json.loads(self.rfile.read(size))
            requests.append((self.client_address[0], magic, reserved, payload))
            if isinstance(response, bytes):
                self.wfile.write(response)
                return
            body = json.dumps(response).encode()
            self.wfile.write(b"ZBXD\x01")
            self.wfile.write(struct.pack("<II", len(body), 0))
            self.wfile.write(body)

    with TCPServer(("127.0.0.1", 0), Receiver) as server:
        thread = Thread(target=server.serve_forever, args=(0.02,), daemon=True)
        thread.start()
        try:
            yield server.server_address[1], requests
        finally:
            server.shutdown()
            thread.join(timeout=2)


class Connectors(unittest.TestCase):
    def setUp(self):
        tmp = BASE / ".local" / "tmp"
        self.assertTrue(en_unidad_local(tmp))
        self.assertEqual(tmp.resolve(), tmp)
        tmp.mkdir(parents=True, exist_ok=True)
        home = Path(self.enterContext(TemporaryDirectory(dir=tmp)))
        self.enterContext(patch.object(bridge, "ROOT", home))
        self.source = home / "observacion" / "etapa3"
        self.source.mkdir(parents=True)
        self.target = home / "conectores" / "etapa3"
        self.input = self.source / "eventos.jsonl"
        self.input.write_bytes((W / "eventos-prueba.jsonl").read_bytes())
        self.output = self.target / "wazuh.jsonl"
        self.events = [json.loads(line) for line in self.input.read_bytes().splitlines()]
        self.sample = json.loads((Z / "metricas-prueba.json").read_bytes())
        self.now = datetime.fromisoformat(self.sample["observed_at"]).timestamp()
        self.publish()

    def publish(self):
        (self.source / "metricas.json").write_text(json.dumps(self.sample), encoding="utf-8")

    def consume(self, port=None, elapsed=0):
        with bridge.consumer("etapa3", port) as reader:
            return reader.once(self.now + elapsed)

    def test_mapping_and_rules(self):
        self.assertEqual(self.consume()["wazuh"], "entregado")
        self.assertEqual(self.output.read_bytes(), (W / "logtest.jsonl").read_bytes())
        self.assertEqual(self.input.read_bytes(), (W / "eventos-prueba.jsonl").read_bytes())
        agent = ET.parse(W / "agente.xml")
        self.assertEqual(agent.findtext(".//log_format"), "json")
        self.assertEqual(agent.findtext(".//only-future-events"), "yes")
        rules = ET.parse(W / "reglas.xml").findall("rule")
        base, *children = rules
        self.assertEqual(base.findtext("decoded_as"), "json")
        self.assertEqual(base.attrib["level"], "0")

        # Verifica predicados de campos. No sustituye el análisis nativo de Wazuh.
        def matches(rule, data):
            return all(
                re.search(f.text, data.get(f.attrib["name"], "")) for f in rule.findall("field")
            )

        hits = {}
        for line in self.output.read_bytes().splitlines():
            row = json.loads(line)
            self.assertTrue(matches(base, row))
            for rule in children:
                self.assertEqual(rule.findtext("if_sid"), base.attrib["id"])
                if matches(rule, row):
                    self.assertNotIn(row["seq"], hits)
                    hits[row["seq"]] = rule.attrib["id"]
        self.assertEqual(hits, {6: "110712", 11: "110711", 12: "110713", 14: "110714"})

    def test_rotation_overlap_restart_and_gap(self):
        lines = self.input.read_bytes().splitlines(keepends=True)
        self.input.write_bytes(b"".join(lines[:5]))
        self.consume()
        (self.source / "eventos.1.jsonl").write_bytes(b"".join(lines[:7]))
        self.input.write_bytes(b"".join(lines[5:]))
        self.consume()
        self.assertEqual(self.consume()["wazuh"], "sin novedades")
        self.assertEqual(self.output.read_bytes(), (W / "logtest.jsonl").read_bytes())
        extra = dict(self.events[-1], seq=20, event_id=self.sample["archive_id"] + "/20")
        self.input.write_bytes(bridge._encode(extra))
        self.assertEqual(self.consume()["eventos_omitidos"], 5)
        self.assertEqual(self.consume()["eventos_omitidos"], 5)

    def test_restart_after_interrupted_append(self):
        self.consume()
        # Simular cursor previo y salida parcial sin perder las líneas completas.
        (self.target / "estado.json").unlink()
        with self.output.open("ab") as out:
            out.write(b'{"event_id":"123')
        self.consume()
        self.assertEqual(self.output.read_bytes(), (W / "logtest.jsonl").read_bytes())
        self.assertEqual(self.consume()["wazuh"], "sin novedades")

    def test_stale_history_and_distinct_actors(self):
        self.events[9]["actor_ref"] = "f" * 32
        self.events[5]["observed_at"] = "2026-12-12T17:58:00Z"
        self.input.write_bytes(b"".join(map(bridge._encode, self.events)))
        self.consume()
        emitted = self.output.read_bytes()
        self.assertNotIn(b"AUTH_BURST", emitted)
        self.assertNotIn(b"ROLE_BURST", emitted)
        self.assertIn(b"IPC_FAILED", emitted)

    def test_invalid_or_incomplete_rows_do_not_poison_window(self):
        self.input.write_bytes(self.input.read_bytes() + b'{"seq":15}\n')
        self.assertIn("error", self.consume()["wazuh"])
        self.assertFalse(self.output.exists())
        self.input.write_bytes((W / "eventos-prueba.jsonl").read_bytes())
        self.consume()
        self.assertEqual(self.output.read_bytes(), (W / "logtest.jsonl").read_bytes())

    def test_protocol_confirmation_and_restart(self):
        with receiver() as (port, requests):
            self.assertEqual(self.consume()["zabbix"], "local")
            self.assertFalse(requests)
            self.assertEqual(self.consume(port)["zabbix"], "confirmado")
            self.assertEqual(self.consume(port)["zabbix"], "confirmado")
            self.assertEqual(len(requests), 1)
            peer, magic, reserved, body = requests[0]
            self.assertEqual((peer, magic, reserved), ("127.0.0.1", b"ZBXD\x01", 0))
            self.assertEqual(body["request"], "sender data")
            (item,) = body["data"]
            self.assertEqual(item["host"], "SOCL-etapa3")
            self.assertEqual(item["key"], "socl.snapshot")
            self.assertEqual(item["clock"], int(self.now))
            self.assertEqual(json.loads(item["value"]), self.sample)
            self.sample.update(run_id="a" * 32, sample_seq=1)
            self.publish()
            self.assertEqual(self.consume(port)["zabbix"], "confirmado")
            self.assertEqual(len(requests), 2)

    def test_failed_partial_and_malformed_replies_never_confirm(self):
        for response in (
            {"response": "success", "info": "processed: 0; failed: 1; total: 1"},
            {"response": "failed", "info": GOOD["info"]},
            b"ZBXD\x01" + struct.pack("<II", 1000000, 0),
            b"ZBXD\x01" + struct.pack("<II", 32, 0) + b"x",
        ):
            with self.subTest(response=response), receiver(response) as (port, requests):
                self.assertEqual(self.consume(port)["zabbix"], "sin confirmación")
                self.assertEqual(len(requests), 1)
        with receiver() as (port, requests):
            self.assertEqual(self.consume(port)["zabbix"], "confirmado")
            self.assertEqual(len(requests), 1)
        self.assertEqual(self.output.read_bytes(), (W / "logtest.jsonl").read_bytes())

    def test_absent_invalid_stale_and_out_of_order(self):
        with receiver() as (port, requests):
            self.assertEqual(self.consume(port, 31)["zabbix"], "sin muestra reciente")
            self.sample["values"]["link_up"] = 2
            self.publish()
            self.assertIn("error", self.consume(port)["zabbix"])
            self.sample["values"]["link_up"] = 0
            self.publish()
            self.consume()
            self.sample["sample_seq"] -= 1
            self.publish()
            self.assertIn("error", self.consume(port)["zabbix"])
            (self.source / "metricas.json").unlink()
            self.assertEqual(self.consume(port)["zabbix"], "sin archivo")
            self.assertFalse(requests)

    def test_projections_exclude_free_text(self):
        self.events[0].update(detail="secreto", actor="secreto")
        self.input.write_bytes(bridge._encode(self.events[0]))
        self.sample["token"] = "secreto"
        self.sample["values"]["free"] = "secreto"
        self.publish()
        self.consume()
        for path in self.target.glob("*.json*"):
            self.assertNotIn(b"secreto", path.read_bytes())

    def test_lock_and_paths(self):
        with bridge.consumer("etapa3"), self.assertRaises(OSError), bridge.consumer("etapa3"):
            self.fail("Se admitió un segundo lector.")
        for bad in ("..", "principal", "con", "ruta/local", "G:\\otro"):
            with self.subTest(name=bad), self.assertRaises(bridge.argparse.ArgumentTypeError):
                bridge._scenario(bad)
        (self.source / "hardlink").hardlink_to(self.input)
        self.assertIn("error", self.consume()["wazuh"])

    def test_template_paths_and_alert_guards(self):
        data = json.loads((Z / "plantilla.json").read_bytes())
        self.assertEqual(data, plantilla.template())
        export = data["zabbix_export"]
        master, *children = export["templates"][0]["items"]
        self.assertEqual((master["type"], master["allowed_hosts"]), ("TRAP", "127.0.0.1"))
        self.assertEqual(len(children), len(self.sample["values"]) + 4)
        for item in children:
            self.assertEqual(item["master_item"]["key"], master["key"])
            (step,) = item["preprocessing"]
            self.assertEqual(step["type"], "JSONPATH")
            value = self.sample
            for key in step["parameters"][0].split(".")[1:]:
                value = value[key]
            self.assertIsNotNone(value)
        self.assertIn(
            "nodata(/SOCL local/socl.snapshot,60s)=1", master["triggers"][0]["expression"]
        )
        for rule in export["triggers"]:
            expr = rule["expression"]
            self.assertIn("nodata(/SOCL local/socl.snapshot,60s)=0", expr)
            self.assertNotIn("tm_age_s", expr)
            self.assertNotIn("alarm_active", expr)
            if "link_up" in expr:
                self.assertIn("min(/SOCL local/socl.link_expected,#3)=1", expr)
                self.assertIn("min(/SOCL local/socl.link_unexpected_loss,#3)=1", expr)
                self.assertIn("min(/SOCL local/socl.snapshot_valid,#3)=1", expr)

    def test_template_conditions_on_synthetic_samples(self):
        """Ejercitar sólo el subconjunto de expresiones usado, sin ejecutar código importado."""
        config = json.loads((Z / "plantilla.json").read_bytes())["zabbix_export"]
        master = config["templates"][0]["items"][0]
        rules = master["triggers"] + config["triggers"]

        def fires(expr, samples, missing):
            def metric(match):
                fn, key, window = match.groups()
                if fn == "nodata":
                    self.assertEqual((key, window), ("snapshot", "60s"))
                    return str(int(missing))
                values = [row[key] for row in samples]
                if fn == "last":
                    return str(values[-3 if window else -1])
                self.assertEqual(window, "#3")
                return str({"count": len, "max": max, "min": min}[fn](values))

            def comparison(clause):
                match = re.fullmatch(r"(\w+)([=<])(\w+)", clause)
                self.assertIsNotNone(match, clause)
                left, op, right = match.groups()
                return left == right if op == "=" else int(left) < int(right)

            reduced = re.sub(r"(\w+)\(/SOCL local/socl\.(\w+)(?:,(#3|60s))?\)", metric, expr)
            return all(
                any(comparison(c) for c in term.strip("()").split(" or "))
                for term in reduced.split(" and ")
            )

        def hits(*, missing=False, restart=False, **overrides):
            samples = [
                dict(self.sample["values"], run_id="abc", sample_seq=seq) for seq in (1, 2, 3)
            ]
            for sample in samples:
                sample.update(overrides)
            if restart:
                samples[-1].update(run_id="def", sample_seq=1)
            return {rule["uuid"] for rule in rules if fires(rule["expression"], samples, missing)}

        def expected(name):
            return {plantilla.uid("trigger/" + name)}

        self.assertFalse(hits())  # LOS previsto, alarma térmica y edad creciente.
        self.assertFalse(hits(integrity_known=0, integrity_ok=0))
        self.assertFalse(hits(restart=True, enlace_alive=0))
        self.assertEqual(hits(missing=True, enlace_alive=0), expected("missing"))
        self.assertEqual(hits(integrity_ok=0), expected("integrity"))
        self.assertEqual(hits(integrity_ok=0, snapshot_valid=0), expected("integrity"))
        self.assertEqual(hits(snapshot_valid=0, storage_free_bytes=0), expected("snapshot"))
        self.assertEqual(hits(snapshot_valid=0, clock_alive=0), expected("service"))
        self.assertEqual(hits(storage_free_bytes=1), expected("storage"))
        self.assertEqual(hits(link_expected=1, link_unexpected_loss=1), expected("link"))
