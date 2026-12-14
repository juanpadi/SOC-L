"""Ensayos locales del lector de Linux con copias sintéticas en la unidad del proyecto."""

import json
import os
import unittest
from pathlib import Path
from unittest.mock import patch

from integraciones.zabbix import monitor
from socl.ubicacion import en_unidad_local
from tests.temporales import TemporaryDirectory

ROOT = Path(__file__).resolve().parents[1]


class ZabbixMonitor(unittest.TestCase):
    def setUp(self):
        tmp = ROOT / ".local" / "tmp"
        self.assertTrue(en_unidad_local(tmp))
        self.assertEqual(tmp.resolve(), tmp)
        tmp.mkdir(parents=True, exist_ok=True)
        self.home = Path(self.enterContext(TemporaryDirectory(dir=tmp)))
        self.source = self.home / "publicaciones"
        self.source.mkdir()
        self.enterContext(patch.object(monitor, "SOURCE", self.source))
        self.enterContext(patch.object(monitor, "STATE", self.home))
        self.send = self.enterContext(patch.object(monitor, "send"))
        sample = ROOT / "integraciones" / "zabbix" / "metricas-prueba.json"
        self.data = json.loads(sample.read_bytes())
        self.now = self.data["values"]["heartbeat"]
        self.yamcs = self.source / "yamcs.json"
        self.yamcs.write_text('{"available":true}', encoding="utf8")
        os.utime(self.yamcs, (self.now, self.now))
        self.metrics = self.source / "metricas.json"
        self.metrics.write_bytes(sample.read_bytes())

    def test_delivery_and_restart_with_cursor(self):
        before = self.metrics.read_bytes()
        cursor, status = monitor.poll(self.now, None)
        self.assertEqual(status, "conectado")
        self.assertEqual(cursor, [self.data["run_id"], self.data["sample_seq"]])
        self.assertEqual(monitor.read(self.home / "entrada"), 1)
        previous = monitor.read(self.home / "acuse.json")
        monitor.poll(self.now + 5, previous)
        self.send.assert_called_once_with(self.data, "SOCL-etapa4", 10051)
        self.assertEqual(before, self.metrics.read_bytes())

    def test_retry_and_freshness_are_independent_of_orbital_contact(self):
        self.assertEqual(self.data["values"]["link_up"], 0)
        self.send.side_effect = OSError("destino detenido")
        self.assertEqual(monitor.poll(self.now, None), (None, "sin acuse de Zabbix"))
        self.assertFalse((self.home / "acuse.json").exists())
        self.assertEqual(monitor.read(self.home / "yamcs"), 1)
        self.send.side_effect = None
        cursor, _ = monitor.poll(self.now + 1, None)
        self.assertTrue(cursor)
        self.assertEqual(monitor.poll(self.now + 31, cursor)[1], "sin muestra válida y reciente")
        monitor.poll(self.now + 46, cursor)
        self.assertEqual(monitor.read(self.home / "yamcs"), 0)
        self.assertEqual(self.send.call_count, 2)

    def test_out_of_order_and_invalid_inputs(self):
        cursor = [self.data["run_id"], self.data["sample_seq"] + 1]
        monitor.poll(self.now, cursor)
        self.metrics.write_text("{}", encoding="utf8")
        monitor.poll(self.now, cursor)
        self.metrics.unlink()
        monitor.poll(self.now, cursor)
        self.assertEqual(monitor.read(self.home / "entrada"), 0)
        self.send.assert_not_called()
        self.assertFalse((self.home / "acuse.json").exists())
