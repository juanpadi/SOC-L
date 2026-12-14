"""Autoridad local, dos procesos de simulación y un archivo descartable por prueba."""

import unittest
from pathlib import Path
from unittest.mock import patch

from socl.avanzado import nave, plan
from socl.avanzado.archivo import ROOT, Forbidden, Invalid
from socl.avanzado.control import Control
from tests.temporales import TemporaryDirectory

# Orden, argumentos, espera hasta la siguiente orden y un canal de efecto imprescindible.
PASS = (
    ("OBC_RESTART", dict(process="PAYLOAD"), 5, "OBC_PAY_PROC"),
    ("FDIR_ACK", dict(alarm="OBC_PROCESS"), 5, "FDIR_ACK_MASK"),
    ("SYS_QUERY", {}, 5, "OBC_QUERIES"),
    ("EPS_CHANNEL", dict(channel="AUX", enabled=False), 5, "EPS_AUX_ON"),
    ("TCS_SELECT", dict(sensor="B"), 5, "TCS_SENSOR"),
    ("TCS_HEATER", dict(heater="BAT", mode="OFF"), 5, "TCS_BAT_CMD"),
    ("TCS_ISOLATE", dict(heater="CAM"), 5, "EPS_W_CAM"),
    ("COMMS_SELECT", dict(chain="RX", side="B"), 5, "COMMS_RX_B"),
    ("ADCS_WHEEL", dict(wheel="R"), 5, "ADCS_TRACK"),
    ("ADCS_MODE", dict(mode="NADIR"), 5, "ADCS_MODE"),
    ("PAY_ACQUIRE", dict(id="PAUSA", priority=1), 5, "PAY_TAG"),
    ("PAY_STOP", {}, 5, "PAY_RESULT"),
    ("PAY_ACQUIRE", dict(id="ENSAYO", priority=2), 35, "PAY_RESULT"),
    ("PAY_DOWNLINK", dict(id="ENSAYO"), 25, "PAY_RESULT"),
    ("PAY_DELETE", dict(id="ENSAYO"), 5, "OBC_FREE"),
    ("OBC_REBOOT", {}, 50, "OBC_BOOT"),
    ("SYS_MODE", dict(mode="NOMINAL"), 5, "OBC_MODE"),
)
ORDERS = {code: args for code, args, _, _ in PASS}


class Autoridad(unittest.TestCase):
    def setUp(self):
        tmp = ROOT / ".local/tmp"
        tmp.mkdir(parents=True, exist_ok=True)
        folder = Path(self.enterContext(TemporaryDirectory(dir=tmp)))
        self.ctrl = Control(folder, validation=True)
        self.addCleanup(self.ctrl.close)

    def act(self, action, role="controller", *, actor=None, **kw):
        store = self.ctrl.store
        self.ctrl.execute(actor or role, [role], store.revision, dict(action=action, **kw))
        return store.state

    def order(self, code, args, **item):
        state = self.act("order", items=[dict(code=code, args=args, **item)])
        return state["commands"][-1]["id"]

    def test_pase_con_16_operaciones_y_efecto_exigido(self):
        self.assertEqual(ORDERS.keys(), nave.COMANDOS.keys())
        self.act("inject", "instructor", at=5, fault="PROCESS_HANG")
        self.act("step", seconds=5)
        for code, args, seconds, effect in PASS:
            with self.subTest(code=code, args=args):
                cid = self.order(code, args)
                if nave.COMANDOS[code]["critical"]:
                    with self.assertRaises(Invalid):
                        self.act("release", id=cid)
                    with self.assertRaises(Forbidden):
                        self.act("approve", "director", actor="controller", id=cid, reason="Propia")
                    self.act("approve", "director", id=cid, reason="Validación independiente")
                    with self.assertRaises(Forbidden):
                        self.act("release", actor="director", id=cid)
                state = self.act("release", id=cid)
                self.assertEqual(state["commands"][-1]["status"], "EJECUTADO")
                with self.assertRaises(Invalid):
                    self.act("release", id=cid)
                state = self.act("step", seconds=seconds)
                c = state["commands"][-1]
                self.assertEqual(c["status"], "VERIFICADO", c)
                history = [p["status"] for p in c["history"]]
                self.assertEqual(
                    history[-5:], ["TRANSMITIDO", "RECIBIDO", "ACEPTADO", "EJECUTADO", "VERIFICADO"]
                )
                self.assertGreater(c["sample_after"], c["sample_before"])
                row = next(r for r in self.ctrl.store.samples if r["seq"] == c["sample_after"])
                v = row["values"]
                self.assertEqual(v["OBC_TC_COUNT"], c["count_before"] + 1)
                for k in ("OBC_TC_COUNT", "OBC_TC_TAG", effect):
                    self.assertFalse(nave.verificar(v, code, args, {k: "SUSPECT"}, c["before"]))
                if code == "PAY_DELETE":
                    self.assertEqual(v["OBC_FREE"], c["before"]["OBC_FREE"] + nave.PRODUCT_MIB)
                    self.assertFalse(nave.verificar(v, code, args, before=v))
                if code == "SYS_QUERY":
                    self.assertFalse(nave.verificar(v, code, args, before=v))
        self.assertEqual(state["last"]["values"]["OBC_MODE"], "NOMINAL")
        self.assertEqual(state["last"]["values"]["OBC_TC_COUNT"], len(PASS))
        self.assertEqual(state["products"], [])
        self.ctrl.store.verify()

    def test_16_sin_permisos_argumentos_incompatibilidad_repeticion_y_caducidad(self):
        at = 5
        disabled = dict(nave.inicial(), boot=1)
        for code, args in ORDERS.items():
            with self.subTest(code=code):
                item = dict(code=code, args=args, at=at)
                with self.assertRaises(Forbidden):
                    self.act("order", "observer", items=[item])
                with self.assertRaises(Invalid):
                    self.order(code, dict(args, extra=True))
                for field, spec in nave.COMANDOS[code]["args"].items():
                    with self.assertRaises(Invalid):
                        self.order(code, {k: v for k, v in args.items() if k != field})
                    bad = {
                        "enum": ["NO_EXISTE", True],
                        "str": ["id con espacios", "A" * 13, 1],
                        "bool": [1, "false"],
                        "int": [0, 4, True, 1.0],
                    }[spec["kind"]]
                    for value in bad:
                        with self.assertRaises(Invalid):
                            self.order(code, dict(args, **{field: value}))
                with self.assertRaisesRegex(ValueError, "Computadora"):
                    nave.ejecutar(disabled, code, args, {})
                revision = self.ctrl.store.revision
                self.order(code, args, at=at)
                with self.assertRaisesRegex(Invalid, "desactualizada"):
                    self.ctrl.execute(
                        "controller", ["controller"], revision, dict(action="order", items=[item])
                    )
                with self.assertRaises(Invalid):
                    self.order(code, args, at=at)
                at += plan.PAY.get(code, 5)
        state = self.act("step", seconds=at)
        self.assertEqual(len(state["commands"]), len(nave.COMANDOS))
        for c in state["commands"]:
            self.assertEqual(c["status"], "TIEMPO AGOTADO", c)
            with self.assertRaises(Invalid):
                self.act("release", id=c["id"])
        self.assertEqual(state["last"]["values"]["OBC_TC_COUNT"], 0)

    def test_ausencia_y_calidad_de_la_muestra_recibida(self):
        for bad in ("quality", "late", "counter", "old", "utc"):
            with self.subTest(bad=bad):
                cid = self.order("SYS_QUERY", {})
                state = self.act("release", id=cid)
                before = state["last"]

                def receive(row, env, bad=bad, before=before):
                    if bad == "quality":
                        row["quality"]["OBC_QUERIES"] = "SUSPECT"
                    elif bad == "late":
                        row["received"] += 15000
                    elif bad == "counter":
                        row["values"]["OBC_QUERIES"] = before["values"]["OBC_QUERIES"]
                    elif bad == "old":
                        row["seq"] = before["seq"]
                    else:
                        row["utc"] = before["utc"]
                    return row

                with patch.object(self.ctrl, "receive", receive):
                    state = self.act("step", seconds=nave.COMANDOS["SYS_QUERY"]["timeout"])
                self.assertEqual(state["commands"][-1]["status"], "TIEMPO AGOTADO")
                state = self.act("step", seconds=5)
                self.assertEqual(state["commands"][-1]["status"], "TIEMPO AGOTADO")
                self.assertNotIn("sample_after", state["commands"][-1])

    def test_sin_telemetria_reciente_antes_de_transmitir(self):
        self.act("inject", "instructor", at=5, fault="GAP")
        self.act("step", seconds=20)
        cid = self.order("EPS_CHANNEL", ORDERS["EPS_CHANNEL"])
        command = self.act("release", id=cid)["commands"][-1]
        self.assertEqual(command["status"], "RECHAZADO")
        self.assertNotIn("TRANSMITIDO", [e["status"] for e in command["history"]])
        timed = self.order("PAY_ACQUIRE", ORDERS["PAY_ACQUIRE"], at=100)
        with self.assertRaisesRegex(Invalid, "vencida"):
            self.act("release", id=timed)
        self.act("step", seconds=10)
        query = self.order("SYS_QUERY", {})
        self.act("release", id=query)
        self.assertEqual(self.act("step", seconds=20)["commands"][-1]["status"], "VERIFICADO")
