"""Contratos sin servicios. La comprobación con las aplicaciones reales está en aceptacion8."""

import unittest
from hashlib import sha256
from pathlib import Path
from threading import Event
from types import SimpleNamespace

from socl.avanzado.archivo import ROOT, Forbidden, Invalid, wall
from socl.campus.practica import Integrated
from socl.campus.programas import choose
from tests.temporales import TemporaryDirectory


class Casos(unittest.TestCase):
    def setUp(self):
        base = ROOT / ".local/tmp"
        base.mkdir(parents=True, exist_ok=True)
        folder = Path(self.enterContext(TemporaryDirectory(dir=base)))
        self.off = False
        self.bad = False
        self.config = "directa"
        self.copia = None
        self.monitoring = True
        self.events = []
        self.net = SimpleNamespace(
            ground=self,
            changed=Event(),
            transit=lambda packet: None if self.off else packet,
            uplink=lambda s, c: not self.off,
            status=lambda *_: {"ground": self.estado()},
            cursor=0,
            failure="",
            y={"available": True},
        )
        self.ctrl = Integrated(folder, self.net)
        self.addCleanup(self.ctrl.close)

    def estado(self):
        return dict(
            activo=self.monitoring,
            sonda=wall() + 1,
            servicio=not self.off,
            zabbix=dict(valid=True, value=int(not self.off), problem=self.off),
            identidad=dict(enabled=False, sessions=0, update_audit=True, logout_audit=True),
            wazuh=dict(agente=True, alerts=[dict(rule=rule) for rule in self.events]),
        )

    def fuente(self):
        return self.config

    def pantalla(self, op, *, actor="asistida"):
        reference = sha256(b"A").hexdigest()
        changed = sha256(b"B").hexdigest()
        if op != "estado":
            self.bad = op in ("alterar", "documentar")
            self.config = "retenida" if op == "alterar" else "directa"
            if op == "restaurar":
                self.copia = self.copia or dict(content="B", sha256=changed, by=actor)
        return dict(
            integra=not self.bad,
            fuente=self.config,
            sha256=changed if self.bad else reference,
            referencia=reference,
            preservada=self.copia,
            regla="550",
            evento=str(int(self.bad)),
            hora=wall(),
        )

    def indisponibilidad(self):
        self.off = True

    def init(self, code):
        self.ctrl.prepare(choose("Cyber Range", code, "Individual", 0, 0))

    def act(self, action, role="controller", **kw):
        self.net.cursor = self.ctrl.store.total
        self.ctrl.execute("p-" + role, [role], self.ctrl.store.revision, dict(action=action, **kw))
        return self.ctrl.view([role])

    def step(self, n):
        return self.act("step", seconds=n)

    def inspect(self, op="verify"):
        return self.act("range", "analyst", operation=op)

    def observacion(self, enabled):
        self.monitoring = enabled

    def test_archivo_sin_falsear_la_temperatura(self):
        self.init("CYB-05")
        view = self.step(20)
        self.assertTrue(self.bad)
        self.assertEqual(view["last"]["values"], self.ctrl.store.state["last"]["values"])
        self.inspect("inspect")
        self.act(
            "record",
            "analyst",
            field="Evidencia",
            owner="ground",
            text="Cambio de huella en el puesto.",
        )
        self.inspect("repair")
        with self.assertRaises(Invalid):
            self.inspect()
        self.step(5)
        self.inspect()

    def test_combinada(self):
        self.init("CYB-06")
        state = self.step(90)
        self.assertEqual(state["last"]["seq"], 2)
        self.off = False
        self.assertTrue(self.step(10)["alarms"]["TCS_HOT"]["active"])
        with self.assertRaises(Invalid):
            self.inspect()
        self.act("order", items=[dict(code="TCS_ISOLATE", args=dict(heater="BAT"))])
        self.act("release", id="C0001")
        self.step(105)
        self.inspect()

    def test_observacion(self):
        self.init("CYB-07")
        self.assertEqual(self.step(25)["last"]["seq"], 6)
        self.assertFalse(self.monitoring)
        with self.assertRaises(Forbidden):
            self.act("range", operation="resume")
        with self.assertRaises(Invalid):
            self.inspect("resume")
        self.act(
            "record",
            "analyst",
            field="Evidencia",
            owner="ground",
            text="Intervalo de sonda sin datos.",
        )
        self.inspect("resume")
        self.inspect()

    def test_administracion(self):
        self.init("CYB-08")
        self.assertTrue(self.step(15)["now"]["sites"][0]["maintenance"])
        with self.assertRaises(Invalid):
            self.inspect()
        self.act("station", "station", operation="enable", name="COR", reason="Vuelta al servicio.")
        self.step(5)
        self.inspect()

    def test_termica(self):
        self.init("CYB-01")
        start = self.step(5)
        h = self.step(95)
        self.assertTrue(h["alarms"]["TCS_HOT"]["active"])
        self.assertEqual(h["last"]["values"]["TCS_BAT_A"], start["last"]["values"]["TCS_BAT_A"])
        hot = self.ctrl.store.samples[-1]["values"]["TCS_BAT_A"]
        self.assertGreater(hot, 42)
        self.assertEqual(self.ctrl.view(["instructor"])["last"]["values"]["TCS_BAT_A"], hot)
        self.assertEqual(self.ctrl.reference()["TCS_BAT_A"], hot)
        with self.assertRaises(Forbidden):
            self.act("range", operation="repair")
        with self.assertRaises(Invalid):
            self.inspect("repair")
        self.inspect("inspect")
        with self.assertRaises(Invalid):
            self.inspect("repair")
        self.act(
            "record", "analyst", field="Evidencia", owner="ground", text="Comprobación del archivo."
        )
        self.act("order", items=[dict(code="TCS_ISOLATE", args=dict(heater="BAT"))])
        self.act("release", id="C0001")
        self.assertEqual(self.step(5)["commands"][0]["status"], "VERIFICADO")
        self.inspect("repair")
        with self.assertRaises(Invalid):
            self.inspect()
        self.step(100)
        self.inspect()
        self.assertFalse(self.bad)
        self.assertEqual(self.ctrl.store.samples[20]["values"]["TCS_BAT_A"], hot)

    def test_disponibilidad(self):
        self.init("CYB-02")
        self.assertEqual(self.step(30)["last"]["seq"], 2)
        with self.assertRaises(Invalid):
            self.inspect()
        self.off = False
        with self.assertRaises(Invalid):
            self.inspect()
        self.step(5)
        self.inspect()

    def test_identidad_sin_evidencia_no_confirma(self):
        self.init("CYB-03")
        self.step(15)
        with self.assertRaises(Invalid):
            self.inspect()
        self.events = ["110725", "110747"]
        self.inspect()
        with self.assertRaises(Invalid):
            self.inspect()

    def test_no_altera_otra_practica(self):
        self.init("NOM")
        self.step(25)
        self.assertFalse(self.bad or self.off)
        with self.assertRaises(Invalid):
            self.inspect("inspect")
