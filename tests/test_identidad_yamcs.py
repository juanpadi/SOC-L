"""Contrato local del cliente OIDC de Yamcs, sin iniciar procesos ni usar credenciales reales."""

import json
import unittest
from pathlib import Path
from unittest.mock import patch
from urllib.parse import parse_qs, urlsplit

from integraciones.identidad import admin
from integraciones.yamcs import servidor
from integraciones.yamcs.servidor import identidad
from tests.temporales import TemporaryDirectory


class IdentidadYamcsTests(unittest.TestCase):
    def setUp(self):
        root = servidor._safe(servidor.BASE / "ensayos")
        root.mkdir(parents=True, exist_ok=True)
        self.home = Path(self.enterContext(TemporaryDirectory(dir=root)))
        (self.home / "etc").mkdir()

    def test_cliente_confidencial_con_retorno_exacto_y_grupo_completo(self):
        config = identidad._config(self.home, "solo-prueba")
        self.assertEqual(config["clientId"], "yamcs-ensayo")
        self.assertEqual(config["redirectUris"], ["http://127.0.0.2:18091/oidc-browser-callback"])
        self.assertEqual(config["webOrigins"], [])
        self.assertTrue(config["standardFlowEnabled"])
        for k in (
            "publicClient",
            "directAccessGrantsEnabled",
            "implicitFlowEnabled",
            "serviceAccountsEnabled",
            "fullScopeAllowed",
        ):
            self.assertFalse(config[k])
        (mapper,) = config["protocolMappers"]
        self.assertEqual(mapper["protocolMapper"], "oidc-group-membership-mapper")
        self.assertEqual(mapper["config"]["claim.name"], "socl_groups")
        self.assertEqual(mapper["config"]["full.path"], "true")
        self.assertEqual(mapper["config"]["id.token.claim"], "true")
        final = identidad._config(servidor.BASE, "solo-prueba")
        self.assertEqual(final["clientId"], "yamcs")
        self.assertEqual(final["redirectUris"], [servidor.URL + "/oidc-browser-callback"])
        self.assertEqual(
            final["attributes"]["backchannel.logout.url"],
            servidor.URL + "/openid/backchannel-logout",
        )

    def test_emergencia_se_mantiene_en_el_origen_oficial(self):
        url = urlsplit(identidad.EMERGENCIA)
        self.assertEqual(url.netloc, "127.0.0.2:18090")
        self.assertEqual(url.path, "/auth/authorize")
        query = parse_qs(url.query)
        self.assertEqual(query["client_id"], ["yamcs-web"])
        self.assertEqual(query["redirect_uri"], [servidor.URL + "/cb"])
        self.assertEqual(query["response_type"], ["code"])

    def test_politica_y_credenciales_restringidas(self):
        key = self.home / "oidc.key"
        key.write_text("incompleta")
        with self.assertRaises(ValueError):
            identidad.configurar(self.home, b"")
        key.write_text("T" * 48)
        policy = identidad.configurar(self.home, b"politica-inicial")
        self.assertTrue(policy.startswith(b"politica-inicial"))
        self.assertEqual(policy.count(b"connect"), 1)
        self.assertIn(b'127.0.0.4:18082", "connect"', policy)
        security = json.loads((self.home / "etc/security.yaml").read_bytes())
        self.assertTrue(security["enabled"])
        self.assertFalse(security["guest"]["superuser"])
        oidc, local = security["authModules"]
        self.assertEqual(oidc["class"], "ConsultaOIDC")
        self.assertEqual(oidc["args"]["attributes"]["name"], ["sub"])
        self.assertEqual(oidc["args"]["issuer"], "http://127.0.0.4:18082/realms/socl")
        self.assertEqual(oidc["args"]["jwksUri"], identidad.ENDPOINT + "/certs")
        self.assertEqual(local["args"]["hasher"], "org.yamcs.security.PBKDF2PasswordHasher")

    def test_reprovision_conserva_clave_y_rechaza_falta_de_confirmacion(self):
        with (
            patch.object(admin, "client", return_value="cliente") as client,
            patch.object(admin, "request") as request,
            patch.object(identidad, "instalar_servidor") as install,
            patch.object(identidad.secrets, "token_urlsafe", return_value="T" * 48) as generate,
        ):
            request.return_value = {"value": "diferente"}
            with self.assertRaises(ValueError):
                identidad.instalar(self.home)
            install.assert_not_called()
            self.assertFalse((self.home / "oidc.key").exists())
            request.return_value = {"value": "T" * 48}
            identidad.instalar(self.home)
            generate.reset_mock()
            identidad.instalar(self.home)
            generate.assert_not_called()
            self.assertEqual(install.call_count, 2)
            self.assertEqual(client.call_args.args[0]["clientId"], "yamcs-ensayo")
            with (
                patch.object(identidad, "_active", return_value=True),
                self.assertRaises(RuntimeError),
            ):
                identidad.instalar(self.home)
            self.assertEqual(client.call_count, 3)
