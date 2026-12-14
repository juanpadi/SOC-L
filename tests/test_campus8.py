"""Controles de acceso, aislamiento, evidencias y relojes de práctica."""

import unittest
from contextlib import closing
from pathlib import Path
from unittest.mock import patch

from socl.avanzado.archivo import ROOT, Forbidden, Invalid
from socl.avanzado.reglas import ROLES
from socl.avanzado.web import create
from socl.campus import sesion
from socl.campus.portal import Portal
from socl.campus.practica import Basic
from socl.campus.programas import PROGRAMS, choose
from tests.temporales import TemporaryDirectory


class Campus(unittest.TestCase):
    def setUp(self):
        root = ROOT / ".local/tmp"
        root.mkdir(parents=True, exist_ok=True)
        tmp = Path(self.enterContext(TemporaryDirectory(dir=root)))
        self.enterContext(patch.object(sesion, "BASE", tmp))
        self.ctrl = self.enterContext(closing(Basic(tmp / "turno")))
        self.portal = Portal("Essential")
        access = sesion.Local(tmp / "acceso", "d" * 16)
        self.client = create(self.ctrl, access, campus=self.portal).test_client()

    def act(self, action, actor="vuelo", roles=("controller",), **kw):
        self.ctrl.execute(actor, roles, self.ctrl.store.revision, dict(action=action, **kw))

    def test_reloj_guiado_para_cada_rol(self):
        self.check_clock("Guiada")

    def test_reloj_individual_para_cada_rol(self):
        self.check_clock("Individual")

    def check_clock(self, mode):
        self.ctrl.prepare(choose("Essential", "TERM", mode, 0, 0))
        for role in ROLES:
            with self.subTest(mode=mode, role=role):
                permissions = self.ctrl.view([role])["permissions"]
                self.assertTrue({"speed", "step"}.issubset(permissions))
                self.assertEqual("order" in permissions, role == "controller")
                before = self.ctrl.store.state["t"]
                self.act("step", role, [role], seconds=5)
                self.assertEqual(self.ctrl.store.state["t"], before + 5)
                self.act("speed", role, [role], speed=5)
                self.assertEqual(self.ctrl.store.state["speed"], 5)
                self.act("speed", role, [role], speed=0)
        with self.assertRaises(Forbidden):
            self.act("order", "seguridad", ["security"])
        with self.assertRaises(Forbidden):
            self.act("step", "sin_rol", [], seconds=5)

    def test_roles_y_relojes(self):
        self.ctrl.prepare(choose("Operations", "TERM", "Evaluación", 60, 2))
        self.assertNotIn("HEATER_STUCK", str(self.ctrl.view(["controller"])))
        self.assertEqual(self.ctrl.view(["instructor"])["tasks"][0]["at"], 95)
        with self.assertRaises(Forbidden):
            self.act("step", seconds=5)
        self.act("start_clock", "t", ["instructor"])
        with self.assertRaises(Forbidden):
            self.act("step", "t", ["instructor"], seconds=3600)
        with self.assertRaises(Forbidden):
            self.act("speed", "t", ["instructor"], speed=30)
        rev = self.ctrl.store.revision
        self.ctrl.clock(10)
        self.assertEqual(self.ctrl.store.state["t"], 10)
        with self.assertRaises(Invalid):
            self.ctrl.execute("t", ["instructor"], rev, dict(action="speed", speed=0, run="otro"))
        self.ctrl.execute(
            "t", ["instructor"], rev, dict(action="speed", speed=0, run=self.ctrl.store.run)
        )
        self.assertEqual(self.ctrl.store.state["speed"], 0)
        with self.assertRaises(Forbidden):
            self.act("exercise", actor="t", roles=["instructor"])
        self.act("finish", actor="t", roles=["instructor"], reason="Cierre de guardia")
        with self.assertRaises(Forbidden):
            self.act("rubric", marks=[4] * 12, text="Criterio del operador")
        self.act(
            "rubric",
            actor="t",
            roles=["instructor"],
            marks=[2] * 12,
            text="Hacen falta referencias al historial.",
        )
        self.assertEqual(len(self.ctrl.view(["controller"])["course"]["review"]["marks"]), 12)

        self.assertEqual(self.ctrl.view(["observer"])["handover"]["review"]["marks"], [2] * 12)
        with self.assertRaises(Forbidden):
            self.act("grade", "t", ["instructor"], diagnosis=3, decision=3, verification=3)

    def test_relevo_definitivo_interrumpe_y_sella(self):
        self.ctrl.prepare(choose("Essential", "NOM", "Guiada", 0, 0))
        self.act("order", items=[dict(code="SYS_QUERY", args={})])
        self.act("deliver", text="Pendiente sin liberar.")
        with self.assertRaises(Forbidden):
            self.act("handover", text="Reemplazar la entrega.")
        memo = self.ctrl.view(["controller"])["handover"]
        self.assertEqual(memo["pending"][0]["status"], "INTERRUMPIDO")
        self.assertEqual(memo["next"], "Pendiente sin liberar.")

    def test_expediente_y_responsables(self):
        self.ctrl.prepare(choose("Essential", "NOM", "Guiada", 0, 0))
        self.act(
            "record",
            field="Escalamiento",
            owner="director",
            text="Revisar las reservas antes de liberar.",
        )
        with self.assertRaises(Forbidden):
            self.act("record", field="Cierre", owner="director", text="Aceptado", ref="R001")
        self.act(
            "record",
            actor="dir",
            roles=["director"],
            field="Cierre",
            owner="director",
            text="Se conservan márgenes.",
            ref="R001",
        )
        self.act("deliver", text="Relevo con reservas verificadas.")
        r = self.ctrl.view(["controller"])
        self.assertIsNone(r["course"]["review"])
        self.assertEqual(r["course"]["outcome"]["delivered"], 0)
        self.assertEqual(r["handover"]["records"][1]["by"], "dir")

    def test_lanzador_no_eleva_rol(self):
        self.ctrl.prepare(choose("Essential", "TERM", "Individual", 0, 0))
        origin = self.portal.origin

        def post(url, data, headers=None):
            return self.client.post(
                url, base_url=origin, json=data, headers={"Origin": origin, **(headers or {})}
            )

        def get(url):
            return self.client.get(url, base_url=origin)

        self.assertEqual(get("/api/state").status_code, 401)
        self.assertEqual(get("/auth/callback").status_code, 404)
        uri = sesion.grant(dict(sid="d" * 16, state="listo", profile="Essential"))
        ticket = uri.split("#inicio=")[1]
        self.assertEqual(
            post("/ingresar", {"ticket": ticket}, {"Origin": "http://otra"}).status_code, 403
        )
        self.assertEqual(post("/ingresar", {"ticket": ticket}).status_code, 200)
        self.assertEqual(post("/ingresar", {"ticket": ticket}).status_code, 403)
        self.assertEqual(get("/api/docente").status_code, 403)
        self.assertEqual(get("/api/manual/instructor").status_code, 404)
        state = get("/api/state").json
        self.assertNotIn("tasks", state)
        self.assertEqual(post("/api/action", {"action": "step", "seconds": 5}).status_code, 403)
        headers = {"X-CSRF": state["csrf"]}
        self.assertEqual(
            post(
                "/api/action",
                {"action": "inject", "fault": "GAP", "at": 5, "revision": state["revision"]},
                headers,
            ).status_code,
            403,
        )
        self.assertEqual(post("/api/panel/zabbix", {}, headers).status_code, 403)
        self.assertEqual(post("/api/logout", {}, headers).status_code, 200)
        self.assertEqual(get("/api/state").status_code, 401)

    def test_frontera(self):
        for spec in (
            ("Essential", "CYB-01", "Individual", 0, 0),
            ("Essential", "NOM", "Evaluación", 0, 0),
            ("Operations", "NOM", "Guiada", 2, 3),
        ):
            with self.assertRaises(Invalid):
                choose(*spec)
        with self.assertRaises(Invalid):
            sesion.folder("../prueba")
        for _ in range(20):
            pick = choose("Essential", "Sorteo", "Guiada", 0, 0)
            self.assertEqual(PROGRAMS[pick["code"]].level, 0)
        self.assertEqual(
            {k for k in PROGRAMS if k.startswith("CYB-")}, {f"CYB-{i:02}" for i in range(1, 11)}
        )
        for k in ("CYB-01", "CYB-02", "CYB-03", "CYB-05", "CYB-06", "CYB-07", "CYB-08"):
            with self.assertRaises(Invalid):
                choose("Operations", k, "Guiada", 0, 0)
