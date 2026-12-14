"""Ensayos aislados sobre vuelo y enlace locales. No se necesita WSL ni una sesión permanente."""

import unittest
from contextlib import closing
from pathlib import Path
from unittest.mock import patch

from socl.avanzado.archivo import ROOT, Forbidden, Invalid
from socl.avanzado.web import create
from socl.campus import sesion
from socl.campus.portal import Portal
from socl.campus.practica import Basic
from socl.campus.programas import choose
from tests.temporales import TemporaryDirectory


class Continuidad(unittest.TestCase):
    def setUp(self):
        base = ROOT / ".local/tmp"
        base.mkdir(parents=True, exist_ok=True)
        tmp = Path(self.enterContext(TemporaryDirectory(dir=base)))
        self.enterContext(patch.object(sesion, "BASE", tmp))
        self.ctrl = self.enterContext(closing(Basic(tmp / "libro")))

    def start(self, code, delay=0, variant=0):
        self.ctrl.prepare(choose("Essential", code, "Individual", delay, variant))

    def act(self, action, role="controller", **kw):
        self.ctrl.execute(role, [role], self.ctrl.store.revision, dict(action=action, **kw))
        return self.ctrl.store.state

    def step(self, seconds):
        return self.act("step", seconds=seconds)

    def record(self, field, text, **kw):
        return self.act("record", field=field, text=text, owner="controller", **kw)

    def operation(self, op, role="controller"):
        return self.act("range", role, operation=op)

    def blocked(self):
        s = self.act(
            "order", items=[dict(code="EPS_CHANNEL", args=dict(channel="AUX", enabled=False))]
        )
        cmd = self.act("release", id=s["commands"][-1]["id"])["commands"][-1]
        self.assertEqual(cmd["status"], "RECHAZADO")
        self.assertNotIn("TRANSMITIDO", [entry["status"] for entry in cmd["history"]])

    def check_success(self):
        self.operation("verify")
        self.ctrl.store.verify()
        panel = self.ctrl.view(["controller"])["course"]["range"]
        self.assertIn("Comprobación técnica", panel["status"])
        self.assertEqual(panel["actions"], [])
        with self.assertRaises(Invalid):
            self.operation("verify")

    def test_falta_edad_invalidez_y_retorno(self):
        self.start("CYB-04", 5, 1)
        prior = self.step(15)["last"]
        self.assertEqual(self.step(25)["last"], prior)
        self.blocked()
        with self.assertRaises(Invalid):
            self.operation("verify")
        invalid = self.step(25)["last"]
        self.assertGreater(invalid["seq"], prior["seq"] + 1)
        self.assertEqual(invalid["quality"]["TCS_CAM"], "INVALID")
        self.record(
            "Evidencia", "Sin muestras durante el pase y lectura de cámara inválida al retomar."
        )
        with self.assertRaises(Invalid):
            self.operation("verify")
        current = self.step(5)["last"]
        self.assertNotIn("TCS_CAM", current["quality"])
        self.assertEqual(self.ctrl.engineering()["rows"][-2]["quality"], invalid["quality"])
        self.check_success()

    def test_diferencia_en_la_presentacion_y_no_en_el_archivo(self):
        self.start("CYB-09")
        self.step(10)
        portal = Portal("Essential")
        access = sesion.Local(sesion.BASE / "acceso", "d" * 16)
        client = create(self.ctrl, access, campus=portal).test_client()
        ticket = sesion.grant(dict(sid=access.sid, profile="Essential", state="listo")).split(
            "#inicio="
        )[1]
        result = client.post(
            "/ingresar",
            base_url=portal.origin,
            headers={"Origin": portal.origin},
            json={"ticket": ticket},
        )
        self.assertEqual(result.status_code, 200)
        self.assertEqual(client.get("/api/docente", base_url=portal.origin).status_code, 403)
        received = client.get("/api/ingenieria/datos", base_url=portal.origin).json["rows"][-1]
        operator = client.get("/api/state", base_url=portal.origin).json
        shown = operator["last"]
        self.assertNotIn("markers", operator["course"])
        self.assertEqual(shown["seq"], received["seq"])
        self.assertEqual(shown["utc"], received["utc"])
        self.assertEqual(shown["quality"]["EPS_SOC"], "SUSPECT")
        v = received["values"]
        self.assertAlmostEqual(v["EPS_SOC"], 100 * v["EPS_WH"] / v["EPS_CAPACITY"], places=3)
        self.assertAlmostEqual(shown["values"]["EPS_SOC"], v["EPS_SOC"] * 0.85, places=4)
        self.assertEqual(self.ctrl.view(["instructor"])["last"]["values"], v)
        self.assertEqual(self.ctrl.reference(), v)
        self.blocked()
        self.operation("inspect")
        with self.assertRaises(Forbidden):
            self.operation("repair")
        with self.assertRaises(Invalid):
            self.operation("repair", "engineer")
        self.record("Evidencia", "Comparación de energía y capacidad con la serie de carga.")
        self.record("Decisión", "Conciliar la representación antes de aprobar nuevas tareas.")
        self.operation("repair", "engineer")
        with self.assertRaises(Invalid):
            self.operation("verify")
        self.step(5)
        self.assertEqual(self.ctrl.engineering()["rows"][-2], received)
        self.assertEqual(self.ctrl.view(["controller"])["last"]["values"], self.ctrl.reference())
        self.check_success()

    def test_traspaso_confirmado_antes_de_reanudar(self):
        self.start("CYB-10")
        self.assertEqual(self.step(15)["tasks"], [])
        self.act("handover", text="Entrego guardia con una ventana activa.")
        self.act("handover", text="Reviso el estado de las órdenes antes de transferir.")
        self.assertEqual(len(self.ctrl.store.state["tasks"]), 1)
        s = self.step(10)
        self.assertEqual(s["previous"], "unexpected")
        self.record("Pendiente", "Control comprobará la próxima trama antes de intervenir.")
        with self.assertRaises(Invalid):
            self.record("Cierre", "Se intenta cerrar sin muestra nueva.", ref="R001")
        self.step(40)
        with self.assertRaises(Forbidden):
            self.act(
                "record",
                "planner",
                field="Cierre",
                owner="planner",
                ref="R001",
                text="Sin comprobación.",
            )
        self.blocked()
        self.record("Cierre", "Control confirmó la secuencia posterior en contacto.", ref="R001")
        with self.assertRaises(Invalid):
            self.operation("verify")
        self.act("handover", text="Recepción contrastada y responsabilidad conciliada.")
        self.check_success()
        end = self.act("deliver", text="Continúa la guardia siguiente con cobertura confirmada.")
        self.assertTrue(end["handover"]["records"][0]["resolved"])

    def test_entrega_no_dispara_una_incidencia(self):
        self.start("CYB-10")
        end = self.act("deliver", text="Entrega individual antes de generar un parte.")
        self.assertEqual(end["tasks"], [])
        self.assertEqual(end["course"]["markers"], [])
