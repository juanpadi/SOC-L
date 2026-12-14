"""Contratos internos. La aceptación con servicios se ejecuta en scripts.aceptacion7."""

import time
import unittest
from pathlib import Path
from types import SimpleNamespace

from integraciones.ingenieria.perfil import analizar
from socl.avanzado.acceso import Access
from socl.avanzado.archivo import ROOT, Forbidden, Invalid, wall
from socl.avanzado.plan import ZERO
from socl.centro.red import Red
from socl.centro.turno import Turno, telegram
from tests.temporales import TemporaryDirectory


class Contratos(unittest.TestCase):
    def setUp(self):
        tmp = ROOT / ".local/tmp"
        tmp.mkdir(exist_ok=True, parents=True)
        self.folder = Path(self.enterContext(TemporaryDirectory(dir=tmp)))
        self.link = lambda p: p
        self.receipts = []
        self.confirmations = []
        self.profile = {}
        self.network = Red(self, self, Access(self.folder))
        self.ctrl = Turno(self.folder / "operacion", self.network)
        self.addCleanup(self.ctrl.close)
        self.network.run = self.ctrl.store.run
        self.network._transfer(self.ctrl)

    activo = True

    def ultimo(self, key):
        return None

    def reloj(self, now, **context):
        self.yamcs_clock = now
        self.yamcs_state = context

    def transita(self, value):
        return self.link(value)

    def estado(self):
        return dict(
            available=True,
            run=self.ctrl.store.run,
            packets=len(self.receipts),
            activo=True,
            servicio=True,
            sonda=wall(),
        )

    def entregar(self, row):
        self.receipts.append(row)
        return len(self.receipts)

    def solicitudes(self):
        return []

    def roles(self, uid, roles):
        self.profile[uid] = roles

    def confirmar(self, key, status, detail, **attrs):
        self.confirmations.append((key, status, attrs))

    def contexto(self, **values):
        self.fresh = values

    def act(self, action, roles=("controller",), actor="op", **data):
        self.ctrl.execute(actor, roles, self.ctrl.store.revision, dict(action=action, **data))
        return self.ctrl.view(roles)

    def native(self, name="SYS_QUERY", args=None):
        account = SimpleNamespace(sub="id-c", role="operador", check=lambda: None)
        self.network.bind("sid", account, time.monotonic() + 60, ["controller"])
        return dict(
            id="b" * 64,
            uid=account.sub,
            run=self.ctrl.store.run,
            issued=wall(),
            code=name,
            args=args or {},
        )

    def test_una_apertura_sin_entrega_reciente_no_declara_recepcion(self):
        def receiver():
            return self.ctrl.view(["controller"])["centro"]["services"]["receiver"]

        start = receiver()
        self.assertTrue(start["archived"] and start["available"])
        self.assertFalse(start["connected"])
        self.assertEqual(start["received_at"], self.ctrl.store.state["last"]["wall"])
        old = self.estado
        self.estado = lambda: dict(old(), ultimo=wall())
        self.act("step", seconds=5)
        live = receiver()
        self.assertFalse(live["archived"])
        self.assertTrue(live["connected"])
        self.assertEqual(live["last_seq"], 2)

    def test_receptor_y_recuperacion(self):
        self.link = lambda p: None
        s = self.act("step", seconds=25)
        self.assertFalse(s["centro"]["services"]["receiver"]["available"])
        self.assertEqual((s["last"]["seq"], s["centro"]["age"]), (1, 25))
        self.network._transfer(self.ctrl)
        self.assertEqual(len(self.receipts), 1)
        self.assertEqual(self.fresh["edad"], 25)
        self.assertEqual(self.yamcs_clock, ZERO + 25000)
        self.assertFalse(self.yamcs_state["servicio"])
        self.link = lambda p: p[:-1] + bytes([p[-1] ^ 1])
        s = self.act("step", seconds=5)
        self.assertEqual(s["centro"]["delivery"]["corrupted"], 1)
        self.link = lambda p: p
        s = self.act("step", seconds=5)
        self.assertEqual(s["last"]["seq"], 8)
        self.assertTrue(s["centro"]["services"]["receiver"]["available"])
        self.network._transfer(self.ctrl)
        self.assertEqual(analizar(self.receipts)["missing"], 6)
        self.assertEqual(self.ctrl.interval(ZERO, ZERO + 5000)["rows"][0]["seq"], 1)
        self.assertEqual(self.ctrl.interval(ZERO + 1, ZERO + 30000)["rows"], [])
        with self.assertRaises(Invalid):
            self.ctrl.interval(ZERO + 1, ZERO)
        with self.assertRaises(Forbidden):
            self.act("import", roles=["analyst"], case="D")

    def test_nativo_sujeto_repeticion_y_confirmacion(self):
        d = self.native()
        for _ in range(2):
            self.network._request(self.ctrl, d)
        s = self.act("step", seconds=5)
        self.network._transfer(self.ctrl)
        self.assertEqual(len(s["commands"]), 1)
        self.assertEqual(s["commands"][0]["source"], "Yamcs")
        self.assertEqual(self.confirmations[-1][1], "Verificado")
        self.assertTrue(self.confirmations[-1][-1]["ok"])
        self.assertEqual(s["last"]["values"]["OBC_QUERIES"], 1)
        self.assertEqual([telegram(x) for x in self.ctrl.engineering()["rows"]], self.receipts)
        self.network.drop("sid")
        self.network._request(self.ctrl, dict(d, id="c" * 64))
        self.assertFalse(self.confirmations[-1][-1]["ok"])
        self.assertEqual(len(self.ctrl.store.state["commands"]), 1)

    def test_nativo_critico(self):
        d = self.native("SYS_MODE", {"mode": "SAFE"})
        self.network._request(self.ctrl, d)
        c = self.ctrl.store.state["commands"][0]
        self.assertEqual(c["status"], "SOLICITADO")
        with self.assertRaises(Forbidden):
            self.act(
                "approve",
                roles=["director"],
                actor=c["requested"],
                id=c["id"],
                reason="misma cuenta",
            )
        self.act("approve", roles=["director"], actor="otra", id=c["id"], reason="riesgo revisado")
        self.act("release", id=c["id"])
        state = self.act("step", seconds=5)
        self.assertEqual(state["commands"][0]["status"], "VERIFICADO")

    def test_caducidad_y_ciclo(self):
        d = self.native()
        for data in [dict(d, issued=wall() - 60000), dict(d, run="otro"), dict(d, uid="otro")]:
            self.network._request(self.ctrl, data)
            self.assertEqual(self.confirmations[-1][1], "Rechazado")
        self.assertFalse(self.ctrl.store.state["commands"])

    def test_instructor_y_migracion_de_ciclo(self):
        role = ["instructor"]
        self.act("finish", role, reason="Etapa concluida.")
        self.act("grade", role, diagnosis=4, decision=4, verification=4, text="Turno documentado.")
        self.act(
            "exercise",
            role,
            scenario="guardia",
            mode="operativo",
            goal="Analizar la continuidad de las entregas.",
        )
        data = self.act("step", seconds=50)
        self.assertNotIn("tasks", data)
        self.assertNotIn("PANEL_DEGRADED", str(data))
        self.assertEqual(data["centro"]["scenario"], "en curso")
        self.assertEqual(data["centro"]["delivery"]["late"], 1)
        self.assertEqual(data["centro"]["delivery"]["duplicates"], 1)
        self.assertEqual(len(self.ctrl.interval(ZERO, ZERO + 50000)["rows"]), 12)
        self.assertIsNotNone(data["last"]["geo"]["lat"])

    def test_transferencia_interrumpida(self):
        items = [
            dict(at=5, code="PAY_ACQUIRE", args=dict(id="SUR", priority=1)),
            dict(at=45, code="PAY_DOWNLINK", station="COR", args=dict(id="SUR")),
        ]
        s = self.act("plan", items=items)
        for item in s["commands"]:
            self.act("release", id=item["id"])
        self.act("step", seconds=50)
        self.link = lambda p: None
        self.act("step", seconds=25)
        self.link = lambda p: p
        end = self.act("step", seconds=5)
        self.assertEqual(end["products"][0]["status"], "PARTIAL")
        with self.assertRaises(Invalid):
            self.ctrl.download("SUR")
