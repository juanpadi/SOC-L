"""Aislamiento, revocación, preflight y autoridad sin tocar cuentas persistentes."""

import json
import time
import unittest
from contextlib import closing
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import Mock, patch

from integraciones.directorio import dominio
from integraciones.tierra.identidad import automaticas
from socl import oidc
from socl.avanzado.acceso import Access, subject
from socl.avanzado.archivo import ROOT, Forbidden, Invalid
from socl.avanzado.reglas import ROLES
from socl.avanzado.web import create
from socl.campus import alta
from socl.campus.funciones import Sesion
from socl.campus.permisos import lectura, mfa
from socl.campus.portal import Portal
from socl.campus.practica import Basic
from socl.campus.programas import choose
from tests.temporales import TemporaryDirectory


class Campus(Access):
    def __init__(self, tmp):
        super().__init__(tmp / "campus", campus=True)
        self.permissions = Access(tmp / "perfiles")
        self.idp = Mock()

    def resolve(self, uid, role):
        return self.campus_roles(uid, role, self.permissions)

    def provider(self):
        return self.idp


class Identidad(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(self.enterContext(TemporaryDirectory(dir=ROOT / ".local/tmp")))
        self.access = Campus(self.tmp)
        self.target = subject("practica")
        self.actor = subject("admin")
        self.access.permissions.assign("admin", ["security"])
        self.access.resolve("practica", "operador")

    def test_roles(self):
        for role in ROLES:
            self.assertEqual(lectura([role], "zabbix", "Operations"), role)
            self.assertEqual(lectura([role], "wazuh", "Cyber Range"), role)
            self.assertIsNone(lectura([role], "wazuh", "Operations"))
            self.assertIsNone(lectura([role], "zabbix", "Essential"))
        self.assertIsNone(lectura(["unknown"], "wazuh", "Cyber Range"))
        self.assertIsNone(lectura(["security"], "admin", "Cyber Range"))

    def test_cambio_persistente_acotado(self):
        change = self.access.grants.change
        data = dict(target=self.target, operation="asignar", revision="inicial")
        for roles in (
            [],
            ["observer", "ground"],
            ["director"],
            ["instructor"],
            ["security"],
            ["ground", "ground"],
            [None],
        ):
            with self.assertRaises(Invalid):
                change(self.actor, dict(data, roles=roles), None)
        with self.assertRaises(Forbidden):
            change(self.target, dict(data, roles=["ground"]), None)
        roles = ["analyst", "ground"]
        change(self.actor, dict(data, roles=roles), None)
        with self.assertRaises(Invalid):
            change(self.actor, dict(data, roles=roles), None)
        other = Campus(self.tmp)
        self.assertEqual(other.resolve("practica", "operador")[1], roles)
        self.assertNotIn("ground", other.permissions.resolve("practica", "operador")[1])
        self.assertNotIn(b"analyst", other.grants.path(self.target).read_bytes())
        with self.assertRaises(Invalid):
            other.resolve("practica", "observador")
        self.access.permissions.assign("practica", ["director"])
        with self.assertRaises(Invalid):
            self.access.resolve("practica", "operador")

    def test_revocacion(self):
        account = Sesion(
            SimpleNamespace(sub="practica", role="operador", auth_time=100), self.access.grants
        )
        account.sid = "sid"
        network = Mock()
        with patch("socl.campus.funciones.time.time", return_value=101):
            self.access.grants.change(
                self.actor,
                dict(operation="revocar", target=self.target, revision="inicial"),
                network,
            )
        self.assertTrue(account.revoked)
        network.drop.assert_called_once_with("sid")
        with self.assertRaises(oidc.Invalid):
            account.check()
        with self.assertRaises(oidc.Denied):
            Sesion(account.account, self.access.grants)
        account.account.auth_time = 102
        fresh = Sesion(account.account, self.access.grants)
        self.assertFalse(fresh.revoked)

    def test_mfa_y_renovacion(self):
        self.assertFalse(mfa(SimpleNamespace(auth_time=200)))
        provider = Mock(client="socl-campus")
        provider._post.side_effect = [
            dict(expires_in=300, access_token="nuevo", refresh_token="rota"),
            dict(
                active=True,
                sub="practica",
                groups=["socl-operador"],
                client_id="socl-campus",
                iss=oidc.ISSUER,
            ),
        ]
        user = oidc.Federated(
            provider,
            dict(expires_in=20, access_token="access", refresh_token="refresh"),
            "practica",
            "operador",
        )
        user.auth_time = 100
        with patch("socl.campus.permisos.time.time", return_value=401):
            self.assertFalse(mfa(user, reciente=True))
            self.assertTrue(mfa(user))
            user.exp = 0
            user.check()
            self.assertEqual(user.access, "nuevo")
            self.assertFalse(mfa(user, reciente=True))

    def test_baja_de_directorio_con_sesion(self):
        ad = Mock()
        ad.child.poll.return_value = None
        ad.account_enabled.return_value = False
        kc = dominio.Federation(ad)
        with (
            patch.object(kc, "active", return_value={"activo": True}),
            patch.object(kc, "member", return_value=True),
        ):
            self.assertFalse(kc.access()["lectura"])

    def test_alta_efimera(self):
        one = automaticas()
        self.assertTrue(one[-1])
        self.assertTrue(all(v is None for v in one[:4]))
        self.assertNotEqual(one[4], automaticas()[4])

    def test_alta_solo_por_pedido_y_sesion_nominativa(self):
        session = oidc.Federated(
            Mock(client="socl-campus"),
            dict(expires_in=20, access_token="t", refresh_token="r"),
            "admin",
            "operador",
        )
        session.auth_session = "sesion"
        session.auth_time = 100
        manager = Sesion(session, self.access.grants)
        with (
            patch("socl.campus.alta.wall", return_value=101000),
            patch("socl.campus.permisos.time.time", return_value=101),
        ):
            with self.assertRaises(Invalid):
                alta.solicitar(self.access, "admin", "alta")
            item = alta.solicitar(self.access, "aula-prueba", "alta")
            for data in (
                dict(item, target="aula-otro"),
                dict(item, action="recuperación"),
                dict(item, id="otra"),
            ):
                with self.assertRaises(Invalid):
                    alta.autorizar(self.access, manager, data)
            with self.assertRaises(Invalid):
                alta.autorizar(self.access, session, item)
            alta.autorizar(self.access, manager, item)
            with self.assertRaises(Invalid):
                alta.autorizar(self.access, manager, item)
            self.assertNotIn(b"aula-prueba", alta.respuesta(self.access, item).read_bytes())
            with patch("integraciones.identidad.admin.request", return_value=[]) as admin:
                with self.assertRaises(Invalid):
                    alta.aplicar(self.access, item)
                admin.assert_called_once_with("GET", "/users/admin/sessions")
                with self.assertRaises(Invalid):
                    alta.aplicar(self.access, item)

    def test_observacion_de_campus_no_asigna_turno_legacy(self):
        self.access.assign("local", ["observer"], scope="turno")
        self.assertEqual(self.access.resolve("local", "turno")[1], ["observer"])
        with self.assertRaises(Invalid):
            self.access.permissions.resolve("local", "turno")

    def test_api(self):
        ctrl = self.enterContext(closing(Basic(self.tmp / "libro")))
        ctrl.prepare(choose("Operations", "TERM", "Evaluación", 60, 2))
        portal = Portal("Operations")
        client = create(ctrl, self.access, campus=portal).test_client()
        ep = "/api/permisos"
        origin = portal.origin
        self.assertEqual(client.get(ep, base_url=origin).status_code, 401)
        account = Mock(sub="practica", role="operador")
        self.access.idp.finish.return_value = ("practica", account)
        client.get("/auth/callback", base_url=origin)
        state = client.get(ep, base_url=origin).get_json()
        self.assertFalse(state["admin"])
        self.assertNotIn("csrf", json.dumps(state["access"]))
        self.assertNotIn("admin", state["available"])
        self.assertFalse(state["directory"])
        headers = {"X-CSRF": state["csrf"], "Origin": origin}
        for path, op in [("", "asignar"), ("/directorio", "iniciar"), ("/aula", "revocar")]:
            resp = client.post(
                ep + path,
                base_url=origin,
                headers=headers,
                json=dict(run=state["run"], operation=op),
            )
            self.assertEqual(resp.status_code, 403)
        self.assertEqual(client.post(ep, base_url=origin, json={}).status_code, 403)
        with patch("socl.avanzado.web.monotonic", return_value=time.monotonic() + 3601):
            self.assertEqual(client.get(ep, base_url=origin).status_code, 401)
        self.assertEqual(client.get(ep, base_url=origin).status_code, 401)
