"""Pruebas sin servicios activos. Las interfaces reales se verifican en la copia independiente."""

import importlib.util
import json
import secrets
import sys
import threading
import time
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import Mock, patch

from integraciones.tierra import acceso, entorno, identidad, portal, recepcion


def guest(name):
    def require(value):
        if not value:
            raise PermissionError()

    scope = {
        "aula_privada": SimpleNamespace(
            END=Path("/terminal"), CYBER=True, NGINX="client_max_body_size 2048;"
        ),
        "continuidad_privada": SimpleNamespace(require=require),
        "control": SimpleNamespace(SECRETO=Path("/solo-copia"), local=Mock()),
    }
    with patch.dict(sys.modules, scope):
        spec = importlib.util.spec_from_file_location(name, entorno.HERE / (name + ".py"))
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        return module


def isolated():
    b = object.__new__(portal.Bridge)
    b.lock = threading.Lock()
    b.key = secrets.token_bytes(32)
    b.pending = {}
    b.users = {}
    b.kind = "zabbix"
    b.origin = "http://127.0.0.13:18083"
    b.channel = Mock()
    b.channel.call.return_value = dict(id="sid-de-prueba", path="/zabbix.php")
    return b


class Tierra8(unittest.TestCase):
    def test_redemption_once_and_revocation(self):
        active = True
        b = isolated()
        subject = "lectora-de-prueba"
        token = b.issue(subject, lambda: active).split("#")[1]
        self.assertNotIn(subject, token)
        cookie, path = b.redeem(token)
        self.assertEqual(path, "/zabbix.php")
        self.assertNotEqual(b.get(cookie).alias, subject)
        with self.assertRaises(PermissionError):
            b.redeem(token)
        active = False
        with self.assertRaises(PermissionError):
            b.get(cookie)
        b.channel.call.assert_called_with("pro-close", sid="sid-de-prueba")
        self.assertFalse(b.users)

    def test_permission_lost_before_access_or_while_idp_unavailable(self):
        b = isolated()
        with self.assertRaises(PermissionError):
            b.issue("operador", lambda: False)
        active = True
        token = b.issue("operador", lambda: active).split("#")[1]
        active = False
        with self.assertRaises(PermissionError):
            b.redeem(token)
        with self.assertRaises(PermissionError):
            b.issue("operador", Mock(side_effect=OSError()))
        with self.assertRaises(PermissionError):
            b.issue("operador", lambda: 1)
        b.channel.call.assert_not_called()

    def test_expired_tickets_and_session_binding(self):
        a, b = isolated(), isolated()
        first = a.issue("prueba", lambda: True).split("#")[1]
        second = b.issue("prueba", lambda: True).split("#")[1]
        self.assertNotEqual(a.pending[first].alias, b.pending[second].alias)
        with self.assertRaises(PermissionError):
            b.redeem(first)
        a.pending[first].expires = time.monotonic() - 2
        with self.assertRaises(PermissionError):
            a.redeem(first)
        cookie, _ = b.redeem(second)
        b.users[cookie].expires = time.monotonic() - 2
        with self.assertRaises(PermissionError):
            b.get(cookie)

    def test_native_catalog_has_no_arbitrary_paths_or_interpreters(self):
        mod = guest("linux_nativa")
        task = object.__new__(mod.Nativa)
        task.lab = Mock()
        for cmd in [
            "sh",
            "ls -l /home",
            "cat /etc/shadow",
            "ss -ltn; id",
            "ls -l /dev",
            "cat /proc/1/environ",
            "ls -l /run",
            "ls -l /mnt",
            "nginx -c /tmp/otro.conf",
        ]:
            with self.subTest(cmd=cmd), self.assertRaises(PermissionError):
                task.native(cmd)
        task.lab.assert_not_called()
        self.assertNotIn("sh", mod.TOOLS)
        self.assertNotIn("bash", mod.TOOLS)
        self.assertIn("nginx -t -c /etc/estacion.conf", mod.COMMANDS)
        self.assertIn("nginx -c /etc/estacion.conf", mod.COMMANDS)

    def test_no_automatic_start_if_configuration_not_validated(self):
        mod = guest("linux_nativa")
        task = object.__new__(mod.Nativa)
        task.lab = Mock()
        task.valid = False
        with self.assertRaises(PermissionError):
            task.native("nginx -c /etc/estacion.conf")
        with self.assertRaises(PermissionError):
            task.native("ed -s /etc/estacion.conf", [0, "texto"])
        task.lab.assert_not_called()

    def test_index_does_not_accept_an_unrelated_source_or_secret(self):
        mod = guest("linux_wazuh")
        row = dict(
            timestamp="2026-12-14T00:00:00Z",
            id="123.456",
            agent={"name": "terminal-aula"},
            rule={"id": "550"},
            data={"secret": "ignorar"},
            full_log="ignorar",
            syscheck={"path": "/srv/estacion/presentacion.txt", "sha256_after": "d" * 64},
        )
        result = mod.event(json.dumps(row))
        self.assertEqual(result["syscheck"]["sha256_after"], "d" * 64)
        self.assertNotIn("ignorar", str(result))
        for diff in [
            {"agent": {"name": "otro"}},
            {"syscheck": {"path": "/tmp/otro"}},
            {"rule": {"id": "110741"}},
            {"rule": {"id": "110725"}},
        ]:
            self.assertIsNone(mod.event(json.dumps(row | diff)))

    def test_other_profiles_cannot_start_actions(self):
        station = recepcion.Estacion(Mock(), Path("sesion"), False)
        with self.assertRaises(PermissionError):
            station.abrir("zabbix", "sujeto", lambda: True)
        with self.assertRaises(PermissionError):
            station.indisponibilidad()
        with self.assertRaises(PermissionError):
            station.pantalla("alterar")
        with self.assertRaises(PermissionError):
            station.preparar_wazuh()
        self.assertNotEqual(acceso.Operator(SimpleNamespace(ip=identidad.PRO)).ip, identidad.IP)

    def test_professional_terminal_does_not_offer_a_combined_recovery(self):
        station = recepcion.Estacion(Mock(), Path("sesion"), False)
        station._professional = True
        station._op = Mock()
        with self.assertRaises(PermissionError):
            station.call("recuperar")
        station._channel.call.assert_not_called()

    def test_wazuh_downloads_its_build_assets_without_general_proxy(self):
        mod = guest("linux_wazuh")
        self.assertTrue(mod.allowed("GET", "/app/data-explorer/discover/"))
        self.assertFalse(mod.allowed("POST", "/app/data-explorer/discover/"))
        panel = object.__new__(mod.Panel)
        panel.sessions = {"lector": {}}
        bundle = "/4141102/bundles/osd-ui-shared-deps/osd-ui-shared-deps.@elastic.js"
        with patch.object(mod, "connection") as connect:
            response = connect.return_value.getresponse.return_value
            response.read.return_value = b"js"
            response.status = 200
            response.getheaders.return_value = []
            self.assertEqual(panel.web("lector", "GET", bundle, "", b"")["status"], 200)
            for method, path in (
                ("POST", bundle),
                ("GET", "/4141102/api/security"),
                ("GET", "/4141102/bundles/%2e%2e/otro.js"),
                ("GET", "/api/security/otra"),
                ("GET", "/api/request"),
                ("POST", "/api/request"),
                ("POST", "/api/saved_objects/index-pattern/equipo"),
                ("POST", "/internal/data-source-management/validate"),
                ("POST", "/api/v1/auth/dashboardsinfo"),
                ("GET", "/app/management"),
                ("POST", "/api/console"),
                ("POST", "/auth/login"),
            ):
                with self.subTest(path=path), self.assertRaises(PermissionError):
                    panel.web("lector", method, path, "", b"")
            connect.assert_called_once_with(18443)

    def test_account_plugin_can_only_read_its_own_identity(self):
        mod = guest("linux_wazuh")
        panel = object.__new__(mod.Panel)
        panel.sessions = {"lector": {}}
        route = "/api/ism/accountInfo"
        with patch.object(mod, "connection") as connect:
            for data in (
                {"path": "/otro"},
                {"path": "/_plugins/_security/api/account", "method": "POST"},
            ):
                body = json.dumps({"endpoint": "transport.request", "data": data}).encode()
                with self.assertRaises(PermissionError):
                    panel.web("lector", "POST", route, "application/json", body)
            with self.assertRaises(PermissionError):
                panel.web(
                    "lector", "POST", "/api/v1/configuration/account", "application/json", b"{}"
                )
            connect.assert_not_called()
            response = connect.return_value.getresponse.return_value
            response.read.return_value = b"{}"
            response.status = 200
            response.getheaders.return_value = []
            valid = json.dumps(mod.ACCOUNT_INFO).encode()
            panel.web("lector", "POST", route, "application/json", valid)
            self.assertEqual(connect.return_value.request.call_args.args[2], valid)

    def test_index_schema_is_strict_and_discover_has_fields(self):
        mod = guest("linux_wazuh")
        panel = object.__new__(mod.Panel)
        panel.index = "wazuh-alerts-4.x-aula-" + "c" * 16
        panel.create_index()
        put = mod.local.call_args
        self.assertEqual(put.args[:2], ("/" + panel.index, "PUT"))
        self.assertEqual(put.args[2]["mappings"]["dynamic"], "strict")
        fields = {row["name"]: row["type"] for row in json.loads(panel.fields)}
        self.assertEqual(fields["timestamp"], "date")
        self.assertEqual(fields["syscheck.path"], "string")
        self.assertEqual(fields["rule.level"], "number")
        self.assertNotIn("full_log", fields)
        self.assertNotIn("data.password", fields)

    def test_browser_requires_a_real_negative_acl_response(self):
        mod = guest("linux_wazuh")
        for status in (200, 404, 503):
            panel = object.__new__(mod.Panel)
            panel.sessions = {}
            panel.users = {}
            panel.pulse = 0
            panel.readers = {"cuenta-prueba": "efimera"}
            panel.index = "prueba"
            panel.indexed = Mock(side_effect=[200, status])
            panel.web = Mock()
            with self.subTest(status=status), self.assertRaises(PermissionError):
                panel.open("lector", probe=True)
            panel.web.assert_not_called()
            self.assertFalse(panel.users)

    def test_heartbeat_stales_even_when_last_document_was_published(self):
        mod = guest("linux_wazuh")
        panel = object.__new__(mod.Panel)
        panel.published = 1
        panel.phase = "listo"
        panel.error = None
        panel.pulse = time.monotonic() - 23
        self.assertFalse(panel.status()["ready"])
        panel.pulse = time.monotonic()
        self.assertTrue(panel.status()["ready"])
        panel.error = "error de lectura"
        self.assertFalse(panel.status()["ready"])

    def test_errors_for_external_requests_are_local(self):
        mod = guest("linux_nativa")
        task = object.__new__(mod.Nativa)
        for path in (
            "https://example.invalid",
            "//otro",
            "/../otro",
            "/api_jsonrpc.php",
            "/index.php",
            "/index_sso.php",
            "/js/test.js\nInjected: 1",
        ):
            with self.subTest(path=path), self.assertRaises(PermissionError):
                task.web("sesion", "GET", path, "", b"")
