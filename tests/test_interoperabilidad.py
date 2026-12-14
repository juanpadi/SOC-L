"""Controles de integración de los contratos de ingeniería y observación."""

import json
import time
import unittest
from contextlib import closing, redirect_stdout
from io import StringIO
from pathlib import Path
from unittest.mock import patch

from integraciones import conectores
from integraciones.yamcs.ensayo import HEADER, UNITS, compare
from socl import __main__ as cli
from socl.archive import Archive
from socl.mission import Mission
from socl.observacion import Observador
from socl.telemetria import verificar_lote
from socl.ubicacion import en_unidad_local
from tests.temporales import TemporaryDirectory
from tests.test_conectores import receiver
from tests.test_referencia import TMP


class IntegrationTests(unittest.TestCase):
    def setUp(self):
        self.assertTrue(en_unidad_local(TMP))
        TMP.mkdir(parents=True, exist_ok=True)
        self.root = Path(self.enterContext(TemporaryDirectory(dir=TMP)))
        self.data = self.root / ".local"
        self.scenario = self.data / "escenarios" / "ensayo"
        self.enterContext(patch.object(cli, "ROOT", self.root))
        self.enterContext(patch.object(conectores, "ROOT", self.data))
        self.enterContext(redirect_stdout(StringIO()))

    def test_cli_real_export_is_reproducible_and_exclusive(self):
        with closing(Mission(Archive(self.scenario), modular=True)) as m:
            m.action("turno", "operador", "HEATER_FAULT", 0)
        files = [self.scenario / f for f in cli.FILES]
        initial = [f.read_bytes() for f in files]
        flags = ["--escenario", "ensayo", "--exportar-tm"]
        with cli.exclusive(self.scenario), self.assertRaises(SystemExit):
            cli.main([*flags, "primero"])
        for label in ("primero", "segundo"):
            cli.main([*flags, label])
        with self.assertRaises(FileExistsError):
            cli.main([*flags, "primero"])
        self.assertEqual(initial, [f.read_bytes() for f in files])
        a, b = (self.data / "telemetria" / label for label in ("primero", "segundo"))
        self.assertEqual(verificar_lote(a), verificar_lote(b))
        self.assertEqual(verificar_lote(a)["same_utc_pairs"], 1)
        self.assertEqual(
            {p.name for p in a.iterdir()}, {"referencia.jsonl", "telemetria.bin", "manifiesto.json"}
        )
        for f in a.iterdir():
            self.assertEqual(f.read_bytes(), (b / f.name).read_bytes())

    def test_real_producer_to_loopback_consumer_and_no_control(self):
        source = self.data / "observacion" / "ensayo"
        target = self.data / "conectores" / "ensayo"
        with closing(Mission(Archive(self.scenario), modular=True)) as mission:
            mission.start()
            rev = mission.action("turno", "operador", "HEATER_FAULT", 0)
            original = mission.store.read()
            with Observador(mission, source, "ensayo", interval=0.1) as obs:
                self.assertTrue(obs.ready.wait(4))
                rev = mission.action("turno", "operador", "ACK", rev)
                deadline = time.monotonic() + 5
                while True:
                    data = json.loads((source / "metricas.json").read_bytes())
                    if (
                        data["values"]["snapshot_valid"]
                        and data["values"]["events_total"] == original["heads"]["events"][0] + 1
                    ):
                        break
                    if time.monotonic() > deadline:
                        self.fail("No llegó el segundo corte de observación.")
                    time.sleep(0.03)
            before = mission.store.read()
            self.assertEqual(before["rev"], rev)
            self.assertEqual(before["tm"], original["tm"])
            self.assertGreaterEqual(data["sample_seq"], 2)
            with receiver() as (port, requests), conectores.consumer("ensayo", port) as consumer:
                result = consumer.once()
                self.assertEqual(
                    result, dict(wazuh="entregado", zabbix="confirmado", eventos_omitidos=0)
                )
                self.assertEqual(consumer.once()["wazuh"], "sin novedades")
                self.assertEqual(
                    consumer.once(data["values"]["heartbeat"] + 32)["zabbix"],
                    "sin muestra reciente",
                )
            self.assertEqual(len(requests), 1)
            packet = json.loads(requests[0][-1]["data"][0]["value"])
            self.assertEqual(packet["values"], data["values"])
            self.assertEqual(packet["values"]["alarm_active"], 1)
            events = [json.loads(row) for row in (target / "wazuh.jsonl").read_bytes().splitlines()]
            self.assertEqual(events[-1]["kind"], "ACK")
            self.assertEqual(len({e["event_id"] for e in events}), len(events))
            self.assertTrue(all(e["socl_signal"] == "NONE" for e in events))
            self.assertEqual(mission.store.read(), before)
            for path in (source, target):
                for f in path.iterdir():
                    content = f.read_bytes()
                    self.assertNotIn(mission.store.key, content)
                    self.assertNotIn(b"turno", content)
                    self.assertNotIn(b"csrf", content)
            mission.store.verify()

    def test_comparator_rejects_invalid_units_time_values_and_omission(self):
        a, b = self.root / "reference", self.root / "decoded"
        with closing(Mission(Archive(self.scenario))) as mission:
            tm = mission.store.rows("tm", 100)[-1]
        a.write_text(json.dumps(tm), encoding="utf-8")
        good = dict(
            generation_ms=tm["utc"],
            sequence=1,
            values=tm | HEADER | {"count": 1, "crc": 46048},
            units=UNITS,
        )
        for change in (
            {"units": dict(UNITS, temp="K")},
            {"generation_ms": 0},
            {"sequence": 0},
            {"values": dict(good["values"], temp=42.0)},
            {"values": dict(good["values"], heater=0)},
        ):
            b.write_text(json.dumps(good | change), encoding="utf-8")
            with self.assertRaises(ValueError):
                compare(a, b)
        b.write_bytes(b"")
        with self.assertRaises(ValueError):
            compare(a, b)
