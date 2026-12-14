"""Pruebas deterministas de ingeniería de la nave sin transporte ni servicios."""

import hashlib
import json
import struct
import unittest
import zlib
from copy import deepcopy

from socl.avanzado import nave
from socl.avanzado.diccionario import ALARMAS, COMANDOS, FALLAS, PARAMETROS


class Nave(unittest.TestCase):
    def setUp(self):
        self.s = nave.inicial()
        self.env = dict(t=0, lat=-31.2, lon=-64.1, sunlit=True, link=True, el=28.5, station="COR")

    def tm(self):
        return nave.telemetria(self.s, self.env)

    def advance(self, seconds, **kwargs):
        self.env.update(kwargs)
        events = []
        while seconds:
            step = min(5, seconds)
            self.env["t"] += step
            events.extend(nave.paso(self.s, step, self.env))
            seconds -= step
        return events

    def command(self, code, **kwargs):
        nave.ejecutar(self.s, code, kwargs, self.env)

    def rejected(self, code, args):
        before = deepcopy(self.s)
        with self.assertRaises(ValueError):
            nave.ejecutar(self.s, code, args, self.env)
        self.assertEqual(before, self.s)

    def test_dictionary_exact_and_finite(self):
        for fault in [None, *FALLAS]:
            with self.subTest(fault=fault):
                self.s = nave.inicial()
                if fault:
                    nave.inyectar(self.s, fault)
                self.advance(15)
                state = deepcopy(self.s)
                tm = self.tm()
                q = nave.calidad(self.s, self.env)
                self.assertEqual(state, self.s)
                self.assertEqual(set(tm), set(PARAMETROS))
                self.assertTrue(100 <= len(tm) <= 150)
                self.assertTrue(set(q) <= set(tm))
                self.assertFalse(set(q.values()) - {"INVALID", "SUSPECT"})
                self.assertEqual(json.loads(json.dumps(self.s, allow_nan=False)), self.s)
                for field, p in PARAMETROS.items():
                    k = p["kind"]
                    self.assertEqual("str" if k == "enum" else k, type(tm[field]).__name__, field)
                    if k == "enum":
                        self.assertIn(tm[field], p["choices"])
                    self.assertEqual(p["period"], 5)
                    self.assertFalse(set(p["dependencies"]) - tm.keys())
                    self.assertRegex(field, r"^[A-Z][A-Z0-9_]+$")
                if fault:
                    public = json.dumps([tm, q, self.s["log"], self.s["alarms"]])
                    self.assertNotIn(fault, public)

    def test_dt_equivalent_and_roundtrip(self):
        nave.inyectar(self.s, "HEATER_STUCK")
        clone = json.loads(json.dumps(self.s))
        self.advance(75)
        for t in range(1, 76):
            nave.paso(clone, 1, dict(self.env, t=t))
        self.assertEqual(clone, self.s)
        for dt in (0, 6, True, 1.5):
            with self.assertRaises(ValueError):
                nave.paso(self.s, dt, self.env)

    def test_catalog_rejects_malformed_values_without_side_effects(self):
        for code, cmd in COMANDOS.items():
            args = {k: v["default"] for k, v in cmd["args"].items()}
            nave.validar(code, args)
            self.assertFalse(nave.verificar(self.tm(), code, args))
            self.rejected(code, dict(args, extra=True))
        self.rejected("UNKNOWN", {})
        self.rejected("SYS_QUERY", None)
        self.rejected("PAY_ACQUIRE", dict(priority=True, id="X"))
        self.rejected("PAY_ACQUIRE", dict(priority=4, id="X"))
        self.rejected("PAY_ACQUIRE", dict(priority=1, id="../path"))
        self.rejected("EPS_CHANNEL", dict(channel="OBC", enabled=False))
        self.rejected("EPS_CHANNEL", dict(channel="AUX", enabled=0))
        for code in ("SYS_MODE", "PAY_DELETE", "OBC_REBOOT"):
            self.assertTrue(COMANDOS[code]["critical"])
        for code in ("SYS_QUERY", "TCS_ISOLATE", "EPS_CHANNEL"):
            self.assertFalse(COMANDOS[code]["critical"])

    def test_query_and_correlation(self):
        self.command("SYS_QUERY")
        self.advance(5)
        tm = self.tm()
        self.assertEqual(tm["OBC_QUERIES"], 1)
        self.assertTrue(nave.verificar(tm, "SYS_QUERY", {}))
        self.command("ADCS_MODE", mode="SUN")
        self.assertFalse(nave.verificar(self.tm(), "SYS_QUERY", {}))
        self.assertFalse(nave.verificar(self.tm(), "ADCS_MODE", {"mode": "SUN"}))
        self.advance(50)
        self.assertTrue(nave.verificar(self.tm(), "ADCS_MODE", {"mode": "SUN"}))
        self.assertLess(self.tm()["ADCS_SUN_ANGLE"], 0.1)
        self.rejected("PAY_ACQUIRE", dict(id="X1", priority=1))

    def test_nominal_first_contact_and_preview_integrity(self):
        from socl.flight import Flight

        f = Flight()
        try:
            self.assertTrue(
                all(f.at(t)["link"] == "COR" and f.at(t)["sunlit"] for t in range(0, 65, 5))
            )
        finally:
            if hasattr(f, "close"):
                f.close()
        capture = dict(id="IMG01", priority=3)
        self.command("PAY_ACQUIRE", **capture)
        self.advance(5)
        self.assertTrue(nave.verificar(self.tm(), "PAY_ACQUIRE", capture))
        self.rejected("ADCS_MODE", {"mode": "HOLD"})
        self.rejected("EPS_CHANNEL", {"channel": "PAY", "enabled": False})
        self.rejected("OBC_REBOOT", {})
        self.advance(25)
        self.assertTrue(nave.verificar(self.tm(), "PAY_ACQUIRE", capture))
        self.assertEqual(self.tm()["OBC_USED"], 48)
        self.rejected("PAY_ACQUIRE", capture)
        args = {"id": "IMG01"}
        self.rejected("PAY_DELETE", args)
        self.command("PAY_DOWNLINK", **args)
        self.advance(24)
        self.assertTrue(nave.verificar(self.tm(), "PAY_DOWNLINK", args))
        p = self.s["products"][0]
        self.assertEqual(p["status"], "DELIVERED")
        self.assertEqual(p["sent"], 48)
        self.assertEqual(p["priority"], 3)
        data = nave.imagen(p)
        self.assertEqual(hashlib.sha256(data).hexdigest(), p["digest"])
        self.assertEqual(data[:8], b"\x89PNG\r\n\x1a\n")
        self.assertEqual(struct.unpack(">II", data[16:24]), (128, 96))
        size = struct.unpack(">I", data[33:37])[0]
        self.assertEqual(len(zlib.decompress(data[41 : 41 + size])), 96 * (1 + 128 * 3))
        self.command("PAY_DELETE", **args)
        self.assertTrue(nave.verificar(self.tm(), "PAY_DELETE", args))
        self.assertEqual(self.tm()["OBC_FREE"], 512)
        self.assertEqual(self.tm()["PAY_DELIVERED"], 1)

    def test_no_contact_interrupts_transfer_only(self):
        self.command("PAY_ACQUIRE", id="A", priority=1)
        self.advance(30, link=False)
        self.assertEqual(self.tm()["PAY_CAPTURED"], 1)
        self.rejected("PAY_DOWNLINK", {"id": "A"})
        self.advance(5, link=True)
        self.command("PAY_DOWNLINK", id="A")
        self.advance(8)
        self.advance(20, link=False)
        self.assertEqual(self.tm()["PAY_STATE"], "PAUSED")
        self.assertEqual(self.s["products"][0]["sent"], 16)
        self.assertEqual(self.tm()["FDIR_ACTIVE"], 0)
        self.assertEqual(self.tm()["COMMS_MISSED"], 0)
        self.advance(5, link=True)
        self.assertEqual(self.tm()["PAY_SENT"], 16)
        self.command("PAY_DOWNLINK", id="A")
        self.advance(16)
        self.assertEqual(self.tm()["PAY_DELIVERED"], 1)
        self.assertEqual(self.tm()["COMMS_VOLUME"], 48)

    def test_eclipse_abort_and_manual_stop(self):
        self.command("PAY_ACQUIRE", id="A", priority=1)
        self.advance(14)
        self.advance(3, sunlit=False)
        self.assertEqual(self.tm()["PAY_ABORTED"], 1)
        self.assertEqual(self.tm()["PAY_ONBOARD"], 0)
        self.assertEqual(nave.calidad(self.s, self.env)["ADCS_SUN_ANGLE"], "INVALID")
        self.rejected("PAY_ACQUIRE", dict(id="B", priority=1))
        self.advance(1, sunlit=True)
        self.command("PAY_ACQUIRE", id="B", priority=1)
        self.command("PAY_STOP")
        self.assertTrue(nave.verificar(self.tm(), "PAY_STOP", {}))
        self.assertEqual(self.tm()["PAY_ABORTED"], 2)

    def test_digest_mismatch_never_marks_delivered(self):
        self.command("PAY_ACQUIRE", id="A", priority=1)
        self.advance(30)
        self.s["products"][0]["lat"] += 1
        self.command("PAY_DOWNLINK", id="A")
        self.advance(24)
        self.assertEqual(self.tm()["PAY_RESULT"], "CORRUPT")
        self.assertFalse(nave.verificar(self.tm(), "PAY_DOWNLINK", {"id": "A"}))
        self.assertEqual(self.tm()["PAY_DELIVERED"], 0)
        self.rejected("PAY_DELETE", {"id": "A"})

    def test_storage_full_preserves_priority_and_product(self):
        nave.inyectar(self.s, "STORE_FULL")
        self.advance(5)
        self.assertEqual(self.tm()["OBC_FREE"], 32)
        self.assertTrue(self.tm()["FDIR_OBC_SPACE"])
        self.rejected("PAY_ACQUIRE", dict(id="X", priority=3))
        name = self.s["products"][0]["id"]
        self.command("PAY_DOWNLINK", id=name)
        self.advance(25)
        self.command("PAY_DELETE", id=name)
        self.advance(5)
        self.assertEqual(self.tm()["OBC_FREE"], 80)
        self.assertFalse(self.tm()["FDIR_OBC_SPACE"])

    def test_heat_protection_ack_is_not_physical_repair(self):
        nave.inyectar(self.s, "HEATER_STUCK")
        self.advance(50)
        self.assertTrue(self.tm()["TCS_BAT_ON"])
        self.assertFalse(self.tm()["TCS_BAT_CMD"])
        self.assertFalse(self.tm()["FDIR_TCS_HOT"])
        events = self.advance(10)
        self.assertEqual([e["kind"] for e in events], ["ALARMA", "FDIR"])
        self.assertEqual(self.tm()["OBC_MODE"], "SAFE")
        self.command("FDIR_ACK", alarm="TCS_HOT")
        self.assertTrue(nave.verificar(self.tm(), "FDIR_ACK", dict(alarm="TCS_HOT")))
        self.assertEqual(self.tm()["EPS_W_BAT"], 38)
        self.command("TCS_ISOLATE", heater="BAT")
        self.assertTrue(nave.verificar(self.tm(), "TCS_ISOLATE", dict(heater="BAT")))
        self.assertEqual(self.tm()["EPS_W_BAT"], 0)
        self.rejected("SYS_MODE", dict(mode="NOMINAL"))
        self.advance(60)
        self.assertFalse(self.tm()["FDIR_TCS_HOT"])
        self.command("SYS_MODE", mode="NOMINAL")
        self.advance(45)
        self.assertTrue(self.tm()["TCS_BAT_ISO"])
        self.assertIn("HEATER_STUCK", self.s["faults"])
        self.rejected("TCS_HEATER", dict(heater="BAT", mode="ON"))

    def test_sensor_disagreement_does_not_label_the_bad_probe(self):
        nave.inyectar(self.s, "SENSOR_BIAS")
        self.advance(5)
        self.assertTrue(self.tm()["FDIR_TCS_DISAGREE"])
        self.assertFalse(self.tm()["FDIR_TCS_HOT"])
        quality = nave.calidad(self.s, self.env)
        self.assertEqual(quality["TCS_BAT_A"], quality["TCS_BAT_B"])
        self.command("TCS_SELECT", sensor="B")
        self.assertTrue(nave.verificar(self.tm(), "TCS_SELECT", dict(sensor="B")))
        self.command("TCS_HEATER", heater="CAM", mode="ON")
        self.assertTrue(self.tm()["TCS_CAM_ON"])
        self.assertFalse(self.tm()["TCS_BAT_ON"])

    def test_budget_and_channel_current_protection(self):
        nave.inyectar(self.s, "PANEL_DEGRADED")
        self.advance(5)
        tm = self.tm()
        self.assertLess(tm["EPS_NET"], 0)
        self.assertAlmostEqual(tm["EPS_PANEL_B"], 0.15 * tm["EPS_PANEL_A"], 4)
        self.command("EPS_CHANNEL", channel="AUX", enabled=False)
        after = self.tm()
        self.assertAlmostEqual(after["EPS_NET"] - tm["EPS_NET"], 12, places=4)
        self.assertTrue(after["FDIR_EPS_ARRAY"])
        self.assertGreater(after["EPS_NET"], 0)
        self.command("EPS_CHANNEL", channel="AUX", enabled=True)
        nave.inyectar(self.s, "AUX_SHORT")
        self.advance(5)
        self.assertTrue(self.tm()["EPS_AUX_TRIP"])
        self.rejected("EPS_CHANNEL", dict(channel="AUX", enabled=True))

    def test_battery_health_and_energy_limits(self):
        initial = self.s["wh"]
        self.advance(60, sunlit=False)
        tm = self.tm()
        self.assertAlmostEqual(initial - self.s["wh"], tm["EPS_LOAD"] / 60 / nave.DISCHARGE_EFF, 5)
        self.assertLess(self.s["soh"], 98.0)
        nave.inyectar(self.s, "BATTERY_LOW")
        self.advance(5)
        self.assertEqual(self.s["mode"], "SAFE")
        self.assertFalse(self.tm()["EPS_PAY_ON"])
        self.rejected("SYS_MODE", dict(mode="NOMINAL"))
        self.advance(1700, sunlit=True)
        self.assertGreater(self.tm()["EPS_SOC"], 35)
        self.rejected("SYS_MODE", dict(mode="NOMINAL"))
        self.command("FDIR_ACK", alarm="EPS_LOW")
        self.command("SYS_MODE", mode="NOMINAL")
        self.s["wh"] = 0.0001
        self.advance(5, sunlit=False)
        self.assertEqual(self.s["mode"], "OFF")
        self.assertFalse(nave.enlace(self.s, self.env))
        self.advance(600, sunlit=True)
        self.assertEqual(self.s["mode"], "SAFE")
        self.assertTrue(nave.enlace(self.s, self.env))

    def test_redundant_wheel_requires_convergence(self):
        nave.inyectar(self.s, "WHEEL_JAM")
        self.advance(16)
        self.assertTrue(self.tm()["FDIR_ADCS_TRACK"])
        self.assertEqual(self.tm()["ADCS_RPM_X"], 0)
        self.command("ADCS_WHEEL", wheel="R")
        self.assertFalse(nave.verificar(self.tm(), "ADCS_WHEEL", dict(wheel="R")))
        self.advance(50)
        self.assertTrue(nave.verificar(self.tm(), "ADCS_WHEEL", dict(wheel="R")))
        self.assertFalse(self.tm()["FDIR_ADCS_TRACK"])
        self.assertGreater(self.tm()["ADCS_RPM_R"], 0)
        self.rejected("ADCS_WHEEL", dict(wheel="X"))

    def test_reset_process_and_watchdog(self):
        nave.inyectar(self.s, "PROCESS_HANG")
        self.advance(5)
        self.assertTrue(self.tm()["FDIR_OBC_PROCESS"])
        self.rejected("PAY_ACQUIRE", dict(id="X", priority=1))
        self.command("OBC_RESTART", process="PAYLOAD")
        self.assertTrue(nave.verificar(self.tm(), "OBC_RESTART", dict(process="PAYLOAD")))
        nave.inyectar(self.s, "CPU_HANG")
        self.advance(5)
        self.assertFalse(nave.enlace(self.s, self.env))
        self.advance(16)
        self.assertTrue(nave.enlace(self.s, self.env))
        self.assertEqual(self.tm()["OBC_WD_COUNT"], 1)
        self.command("OBC_REBOOT")
        self.assertFalse(nave.verificar(self.tm(), "OBC_REBOOT", {}))
        self.advance(10)
        self.assertTrue(nave.verificar(self.tm(), "OBC_REBOOT", {}))

    def test_link_direction_and_autonomous_redundancy(self):
        for branch in ("TX", "RX"):
            with self.subTest(branch=branch):
                self.s = nave.inicial()
                nave.inyectar(self.s, branch + "_LOSS")
                self.advance(10)
                self.assertEqual(nave.enlace(self.s, self.env), branch == "RX")
                self.assertEqual(nave.subida(self.s, self.env), branch == "TX")
                self.advance(5)
                self.assertTrue(nave.enlace(self.s, self.env))
                self.assertTrue(nave.subida(self.s, self.env))
                self.assertEqual(self.tm()["COMMS_SWITCHES"], 1)
                self.rejected("COMMS_SELECT", dict(chain=branch, side="A"))
                self.assertEqual(self.tm()["COMMS_MISSED"], 2 if branch == "TX" else 0)
                self.assertTrue(self.tm()["FDIR_UNACK"])
                self.assertEqual(set(self.s["alarms"]) - ALARMAS.keys(), set())
