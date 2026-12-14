"""Autorización nativa, filtros y vigencia sin abrir servicios ni leer datos del usuario."""

import json
import unittest
from unittest.mock import patch

from integraciones.tierra import linux_proxy, linux_zabbix, portal
from tests.test_tierra8_acceso import guest, isolated


class Vistas(unittest.TestCase):
    def test_directorio_proyecta_la_operacion_pero_no_la_identidad(self):
        panel = guest("linux_wazuh")
        row = {
            "agent": {"name": "socl-prueba", "id": "000"},
            "rule": {"id": "110752", "groups": ["identidad"]},
            "id": "120.5",
            "timestamp": "2026-12-14T03:10:20+00:00",
            "data": {
                "socl_stream": "socl.ground.v7",
                "accion": "DIRECTORIO",
                "operacion": "revocar",
                "usuario": "privado",
            },
        }
        output = panel.event(json.dumps(row))
        self.assertEqual(output["data"]["operacion"], "revocar")
        self.assertNotIn("privado", json.dumps(output))
        row["data"]["socl_stream"] = "otra"
        self.assertIsNone(panel.event(json.dumps(row)))

    def test_consultas_agregadas_solo_del_indice_de_la_copia(self):
        def build(target, **data):
            return json.dumps(dict(index=target, body=dict(query={"bool": {}}, **data))).encode()

        for body in (build("a", aggs={"top_alerts_compliance": {}}), build("a", size=5)):
            data = json.loads(linux_proxy.alert_query("a", body))
            self.assertEqual(data["index"], "a")
            self.assertIn(data["body"]["size"], (0, 5))
        for doc in (
            build("b", size=5),
            build("a", size=500),
            build("a", size=5, indices=["b"]),
            build("a", aggs={"x": {"script": "fuera-de-alcance"}}),
            build("a", size=5, sort={"_script": {}}),
        ):
            with self.assertRaises(PermissionError):
                linux_proxy.alert_query("a", doc)

    def test_renovacion_por_uso_con_vigencia_y_tope(self):
        with patch.object(portal.time, "monotonic", return_value=50) as now:
            bridge = isolated()
            key, _ = bridge.redeem(bridge.issue("lector", lambda: True).split("#")[1])
            for minute in range(10, 240, 10):
                now.return_value = 50 + minute * 60
                session = bridge.get(key)
                self.assertGreater(session.expires, now())
                self.assertLessEqual(session.expires, 50 + portal.MAX_TIME)
            now.return_value = 50 + portal.MAX_TIME
            with self.assertRaises(portal.Expired):
                bridge.get(key)
            self.assertFalse(bridge.users)

    def test_ociosidad_y_revocacion_son_distintas(self):
        with patch.object(portal.time, "monotonic", return_value=80) as now:
            bridge = isolated()
            active = True
            key, _ = bridge.redeem(bridge.issue("lector", lambda: active).split("#")[1])
            now.return_value += portal.IDLE
            with self.assertRaises(portal.Expired):
                bridge.get(key)
            key, _ = bridge.redeem(bridge.issue("lector", lambda: active).split("#")[1])
            active = False
            with self.assertRaises(PermissionError) as rejection:
                bridge.get(key)
            self.assertNotIsInstance(rejection.exception, portal.Expired)
            self.assertFalse(bridge.users)

    def test_gestor_lectura_acotada(self):
        def request(**overrides):
            value = dict(id="default", method="GET", path="/agents", body={"params": {"limit": 2}})
            value.update(overrides)
            return json.loads(linux_proxy.manager_query("/api/request", json.dumps(value).encode()))

        self.assertEqual(request()["body"]["params"], {"limit": 2})
        for item in (
            {"method": "DELETE"},
            {"method": "PUT"},
            {"method": "POST"},
            {"id": "otro"},
            {"path": "/security/users"},
            {"path": "/agents/002"},
            {"path": "/rules"},
            {"path": "/manager/configuration"},
            {"path": "/agents?pretty=true"},
            {"body": {"headers": {"x-user": "otro"}}},
            {"body": {"body": {"data": "otras"}}},
            {"body": {"params": {"url": "otra"}}},
            {"body": {"params": {"select": {}}}},
        ):
            with self.subTest(item=item), self.assertRaises(PermissionError):
                request(**item)

    def test_consulta_del_gestor_ignora_parametros_de_conexion(self):
        values = linux_proxy.manager_query("/api/check-api", b'{"id":"default","url":"otra"}')
        self.assertEqual(json.loads(values), {"id": "default", "forceRefresh": False})
        for body in (b'{"id":"otro"}', b"{}", b"[]", b"", b'{"id":"default","password":""}'):
            with self.assertRaises(PermissionError):
                linux_proxy.manager_query("/api/check-api", body)

    def test_dashboard_de_investigacion(self):
        panel = guest("linux_wazuh")
        for target in (
            "/app/discover",
            "/hosts/apis",
            "/app/file-integrity-monitoring",
            "/app/endpoints-summary",
            "/app/threat-hunting",
        ):
            self.assertTrue(panel.allowed("GET", target))
            self.assertFalse(panel.allowed("POST", target))
        for target in (
            "/app/server-apis",
            "/api/request",
            "/app/rules",
            "/app/security",
            "/api/saved_objects/index-pattern/otro",
            "/utils/configuration",
        ):
            self.assertFalse(panel.allowed("PUT", target))
            self.assertFalse(panel.allowed("POST", target))

    def test_acciones_php(self):
        allowed = linux_zabbix.permit
        for action in ("dashboard.view", "host.view", "problem.view", "latest.view"):
            self.assertTrue(allowed("GET", "/zabbix.php?action=" + action, "", b""))
        self.assertTrue(allowed("GET", "/history.php?action=showvalues", "", b""))
        for action in (
            "user.edit",
            "dashboard.update",
            "host.delete",
            "user.create",
            "latest.view&action=user.edit",
            "latest.view&%61ction=user.edit",
        ):
            self.assertFalse(allowed("GET", "/zabbix.php?action=" + action, "", b""))
        for fmt, body in (
            ("application/json", b'{"action":"user.edit"}'),
            ("application/x-www-form-urlencoded", b"action=host.delete"),
        ):
            self.assertFalse(allowed("POST", "/zabbix.php?action=latest.view", fmt, body))
        self.assertFalse(
            allowed("GET", "/jsrpc.php?method=multiselect.get&object_name=users", "", b"")
        )
