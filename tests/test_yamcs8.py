"""Contratos de separación de puesto y revocación local, sin abrir un servidor."""

import json
import unittest
from pathlib import Path
from unittest.mock import Mock, patch

from integraciones.identidad import admin
from integraciones.yamcs.avanzado import Centro, instancia
from tests.temporales import TemporaryDirectory

UID = "11111111-2222-3333-aaaa-555555555555"


class Puestos(unittest.TestCase):
    def setUp(self):
        tmp = instancia.ROOT / ".local/tmp"
        tmp.mkdir(exist_ok=True, parents=True)
        self.base = Path(self.enterContext(TemporaryDirectory(dir=tmp)))
        self.enterContext(patch.object(instancia, "BASE", self.base))

    def test_puestos_independientes(self):
        active = Centro()
        lab = Centro(campus=True)
        trial = Centro(validation=True)
        self.assertEqual(
            [c.host for c in [active, lab, trial]], ["127.0.0.8", "127.0.0.16", "127.0.0.9"]
        )
        self.assertEqual(len({c.home for c in (active, lab, trial)}), 3)
        self.assertEqual(lab.home.name, "yamcs-campus")
        for args in [dict(campus=True, validation=True), dict(campus=1), dict(validation="yes")]:
            with self.assertRaises(ValueError):
                Centro(**args)

    def test_cliente_campus_aislado(self):
        with (
            patch.object(admin, "HOST", "127.0.0.4"),
            patch.object(admin, "request", side_effect=[[], None, [dict(id=UID)]]) as call,
            patch.object(instancia, "save"),
        ):
            instancia.identity(self.base, instancia.CAMPUS, False)
            params = call.call_args_list[1].args[2]
            self.assertEqual(params["clientId"], "yamcs-campus")
            self.assertEqual(
                params["redirectUris"], ["http://127.0.0.16:18090/oidc-browser-callback"]
            )
            self.assertFalse(params["publicClient"])
            self.assertFalse(params["serviceAccountsEnabled"])
        with patch.object(admin, "HOST", "127.0.0.5"), patch.object(admin, "request") as call:
            with self.assertRaises(ValueError):
                instancia.identity(self.base, instancia.CAMPUS, True)
            call.assert_not_called()

    def test_cruce_de_credenciales(self):
        etc = self.base / "etc"
        etc.mkdir()
        cfg = dict(validation=False, client="yamcs-turno")
        with self.assertRaises(ValueError):
            instancia._config(self.base, instancia.CAMPUS, "111111111111", cfg, {})
        cfg.update(client="yamcs-campus")
        with self.assertRaises(ValueError):
            instancia._config(self.base, instancia.OPERATIONS, "111111111111", cfg, {})
        instancia._config(
            self.base, instancia.CAMPUS, "111111111111", cfg, dict(monitor="temporal")
        )
        oidc = json.loads((etc / "security.yaml").read_bytes())["authModules"][0]["args"]
        self.assertEqual(oidc["clientId"], "yamcs-campus")
        self.assertEqual(oidc["issuer"], "http://127.0.0.4:18082/realms/socl")
        self.assertIn("127.0.0.16", (etc / "servidor.policy").read_text())
        self.assertEqual(
            json.loads((etc / "yamcs.yaml").read_bytes())["services"][0]["class"], "Servidor"
        )
        rules = json.loads((etc / "canal.json").read_bytes())["commands"]
        self.assertEqual(rules, {k: v["args"] for k, v in instancia.COMANDOS.items()})

    def _mock(self):
        c = Centro(validation=True)
        c.home = self.base
        c.run = "222222222222"
        c.process = Mock()
        c.process.poll.return_value = None
        c._channel = bytes(range(32))
        c._path("lectores.json").parent.mkdir(parents=True)
        return c

    def test_permiso_de_lectura_revocable(self):
        c = self._mock()
        for role in ("observer", "planner", "director", "analyst", "instructor", "station"):
            c.roles(UID, [role])
            self.assertFalse(c._read("lectores.json")[UID]["controller"])
            self.assertFalse(c._read("activos.json"))
        c.roles(UID, [])
        self.assertFalse(c._read("lectores.json"))

    def test_sesion_no_revive_al_rehabilitar(self):
        c = self._mock()

        def grant(roles, t):
            with patch("integraciones.yamcs.avanzado.time.time", return_value=t):
                c.roles(UID, roles)
            return c._read("lectores.json").get(UID, {}).get("epoch")

        previous = grant(["controller"], 1)
        self.assertEqual(grant(["controller"], 5), previous)
        expired = grant(["controller"], 307)
        self.assertNotEqual(expired, previous)
        read = grant(["observer"], 309)
        self.assertNotEqual(expired, read)
        self.assertIsNone(grant([], 310))
        self.assertNotEqual(read, grant(["observer"], 311))

    def test_roles_imposibles(self):
        c = self._mock()
        for roles in (
            ["controller", "director"],
            ["controller", "observer"],
            ["observer", "planner"],
            ["controller", "controller"],
            ["inventado"],
            "controller",
            None,
        ):
            c.roles(UID, ["controller"])
            c.roles(UID, roles)
            self.assertFalse(c._read("activos.json"))
            self.assertFalse(c._read("lectores.json"))
