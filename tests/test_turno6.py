"""Turnos descartables con los procesos reales de vuelo y recepción."""

import json
import sqlite3
import unittest
from pathlib import Path
from unittest.mock import patch

from socl.avanzado.archivo import ROOT, Corrupt, Forbidden, Invalid, Ledger
from socl.avanzado.control import Control
from tests.temporales import TemporaryDirectory


class Turno(unittest.TestCase):
    def setUp(self):
        tmp = ROOT / ".local/tmp"
        tmp.mkdir(parents=True, exist_ok=True)
        self.folder = Path(self.enterContext(TemporaryDirectory(dir=tmp)))
        self.ctrl = Control(self.folder)
        self.addCleanup(self.ctrl.close)

    def do(self, action, user="vuelo", roles=("controller", "planner", "station"), **kwargs):
        self.ctrl.execute(user, roles, self.ctrl.store.revision, dict(action=action, **kwargs))
        return self.view()

    def view(self):
        return self.ctrl.view(["controller"])

    def tc(self, code, **args):
        item = self.do("order", items=[dict(code=code, args=args)])["commands"][-1]
        self.do("release", id=item["id"])
        cmd = self.do("step", seconds=5)["commands"][-1]
        self.assertEqual(cmd["status"], "VERIFICADO", cmd)

    def fault(self, code):
        self.do("inject", "docente", ["instructor"], at=5, fault=code)

    def test_escena(self):
        items = [
            dict(at=5, code="PAY_ACQUIRE", args=dict(id="CBA", priority=2)),
            dict(at=45, station="COR", code="PAY_DOWNLINK", args=dict(id="CBA")),
        ]
        s = self.do("plan", items=items)
        with self.assertRaises(Invalid):
            self.do("plan", items=items)
        for c in s["commands"]:
            self.do("release", id=c["id"])
        mid = self.do("step", seconds=40)
        self.assertEqual(mid["products"][0]["status"], "STORED")
        with self.assertRaises(Invalid):
            self.ctrl.download("CBA")
        end = self.do("step", seconds=35)
        self.assertEqual(end["products"][0]["status"], "DELIVERED")
        self.assertTrue(self.ctrl.download("CBA").startswith(b"\x89PNG"))
        self.assertEqual([c["status"] for c in end["commands"]], ["VERIFICADO"] * 2)
        self.assertTrue(all(c["sample_before"] < c["sample_after"] for c in end["commands"]))

    def test_caso_oculto_y_retorno(self):
        self.fault("HEATER_STUCK")
        before = self.do("step", seconds=75)
        self.assertNotIn("HEATER_STUCK", json.dumps(before))
        self.assertNotIn("tasks", before)
        self.assertTrue(before["alarms"]["TCS_HOT"]["active"])
        self.tc("TCS_ISOLATE", heater="BAT")
        self.tc("FDIR_ACK", alarm="TCS_HOT")
        self.do("step", seconds=90)
        c = self.do("order", items=[dict(code="SYS_MODE", args=dict(mode="NOMINAL"))])["commands"][
            -1
        ]
        self.assertEqual(c["status"], "SOLICITADO")
        with self.assertRaises(Invalid):
            self.do("release", id=c["id"])
        with self.assertRaises(Forbidden):
            self.do("approve", roles=["director"], id=c["id"], reason="Autorización propia")
        self.do("approve", "directora", ["director"], id=c["id"], reason="Temperatura verificada")
        self.do("release", id=c["id"])
        end = self.do("step", seconds=5)
        self.assertEqual(end["commands"][-1]["status"], "VERIFICADO")
        self.assertEqual(end["last"]["values"]["OBC_MODE"], "NOMINAL")
        self.assertTrue(end["last"]["values"]["TCS_BAT_ISO"])
        self.assertIn(
            "HEATER_STUCK",
            json.dumps(self.do("finish", "docente", ["instructor"], reason="Fin de la práctica")),
        )

    def test_balance_y_relevo(self):
        self.fault("PANEL_DEGRADED")
        p = self.do("step", seconds=10)
        self.tc("EPS_CHANNEL", channel="AUX", enabled=False)
        after = self.view()
        self.assertLess(after["projection"]["load_w"], p["projection"]["load_w"])
        self.assertGreater(after["projection"]["dark_minutes"], p["projection"]["dark_minutes"])
        self.do("incident", domain="MISIÓN", text="Asimetría de paneles", ref="C0001")
        s = self.do("handover", text="Verificar energía al siguiente eclipse")
        self.assertTrue(s["handover"]["cases"])
        self.assertIn("EPS_ARRAY", s["handover"]["restrictions"])

    def test_estacion(self):
        self.fault("GS_COR")
        s = self.do("step", seconds=5)
        self.assertIsNone(s["now"]["station"])
        self.assertEqual(s["last"]["seq"], 1)
        with self.assertRaises(Invalid):
            self.do("order", items=[dict(code="SYS_QUERY", args={}, station="COR")])
        item = dict(code="SYS_QUERY", args={}, at=5240, station="USH")
        self.do("order", items=[item])
        self.do("release", id="C0001")
        self.do("station", operation="select", name="USH", reason="Pase austral")
        end = self.do("step", seconds=5245)
        self.assertEqual(end["commands"][0]["status"], "VERIFICADO")
        self.assertEqual(end["last"]["station"], "USH")
        self.assertFalse(end["incidents"])

    def test_sin_acuse_y_errores(self):
        with self.assertRaises(Forbidden):
            self.do("order", roles=["observer"], items=[])
        with self.assertRaises(Invalid):
            self.do("order", items=[dict(code="OTRO", args={})])
        with self.assertRaises(Invalid):
            self.do("order", items=[dict(code="EPS_CHANNEL", args=dict(enabled=1, channel="AUX"))])
        self.fault("GAP")
        self.do("order", items=[dict(code="SYS_QUERY", args={})])
        self.do("release", id="C0001")
        state = self.do("step", seconds=35)
        self.assertEqual(state["commands"][0]["status"], "TIEMPO AGOTADO")
        self.assertEqual(state["last"]["seq"], 1)
        self.assertEqual(state["previous"], "unexpected")
        self.assertFalse(state["incidents"])

    def test_diferida_y_duplicada(self):
        from integraciones.ingenieria import analizar

        self.fault("DELAY")
        self.do("inject", "instructor", ["instructor"], at=10, fault="DUP")
        s = self.do("step", seconds=20)
        rows = self.ctrl.engineering()["rows"]
        self.assertEqual([r["seq"] for r in rows], [1, 3, 3, 4, 2, 5])
        self.assertEqual(s["last"]["seq"], 5)
        self.assertEqual(s["now"]["sites"][0]["received"], 4)
        status = analizar(rows)
        for k in ("duplicates", "late", "out_of_order"):
            self.assertEqual(status[k], 1)
        self.assertEqual(status["missing"], 0)

    def test_conflicto_durante_toma_verificada(self):
        item = dict(code="PAY_ACQUIRE", args=dict(id="AZUL", priority=1), at=5)
        self.do("plan", items=[item])
        self.do("release", id="C0001")
        self.do("step", seconds=10)
        with self.assertRaises(Invalid):
            self.do("plan", items=[dict(item, at=15, args=dict(id="ROJO", priority=2))])
        self.do("plan", items=[dict(code="PAY_DOWNLINK", args=dict(id="AZUL"), at=45)])

    def test_evidencia_separada(self):
        from socl.avanzado.control import ground_result

        self.enterContext(patch("socl.avanzado.control.BASE", self.folder))
        folder = self.folder / "tierra"
        token = "a" * 32
        session = folder / token
        session.mkdir(parents=True)
        record = session / "resultado.json"
        data = dict(
            schema="socl.ground.v1",
            run_id=token,
            measured_at="2026-12-13T19:58:30Z",
            validation=True,
            cases=dict(D=dict(ok=True, expected="Recuperación", observed=dict(up=True))),
        )
        latest = folder / "resultado.json"
        record.write_text(json.dumps(data))
        latest.write_bytes(record.read_bytes())
        self.assertIsNone(ground_result())
        self.assertEqual(ground_result(True)["run_id"], token)
        data["validation"] = False
        aula = folder / "aula.json"
        aula.write_text(json.dumps(data))
        self.assertIsNone(ground_result())
        record.write_bytes(aula.read_bytes())
        self.assertIsNone(ground_result(True))
        for attempt in ("b" * 32, token, token):
            if attempt != token or self.view()["evidence"]:
                with self.assertRaises(Invalid):
                    self.do("import", "analista", ["analyst"], case="D", run=attempt)
            else:
                self.do("import", "analista", ["analyst"], case="D", run=attempt)
        self.assertEqual(self.view()["evidence"][0]["id"], "D-" + token)

    def test_archivo(self):
        end = self.do("step", seconds=15)
        check = Ledger(self.folder)
        self.assertEqual(check.state["last"], end["last"])
        check.close()
        with sqlite3.connect(self.folder / "turno.sqlite") as cx:
            cx.execute("UPDATE ledger SET mac=zeroblob(32) WHERE revision=1")
        cx.close()
        with self.assertRaises(Corrupt):
            self.view()
        with self.assertRaises(Corrupt):
            Ledger(self.folder)
