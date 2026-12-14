"""El arranque sigue esperando a todas las pruebas aunque se solapen las operaciones."""

import json
import sys
import unittest
from types import SimpleNamespace
from unittest.mock import MagicMock, Mock, patch

from integraciones.tierra import linux_proxy, portal
from tests.test_tierra8_acceso import guest


class Preparacion(unittest.TestCase):
    def test_puentes_literales_sin_consulta_inversa(self):
        for addr in portal.ADDRESSES.values():
            server = object.__new__(portal.Local)
            server.server_address = addr
            with (
                patch("socket.getfqdn", side_effect=AssertionError("DNS")),
                patch.object(portal.TCPServer, "server_bind") as bind,
            ):
                server.server_bind()
            bind.assert_called_once_with(server)
            self.assertEqual((server.server_name, server.server_port), addr)
            self.assertFalse(server.allow_reuse_address)

    def test_lote_privado_confirma_el_catalogo_completo(self):
        mod = guest("linux_wazuh")
        panel = object.__new__(mod.Panel)
        panel.index = "wazuh-alerts-4.x-aula-" + "1" * 16
        panel.fields = json.dumps([{"name": "agent.name"}, {"name": "rule.id"}])

        def submit(rows):
            self.assertFalse(mod.allowed("POST", "/api/saved_objects/_bulk_create?overwrite=true"))
            self.assertEqual(len(rows), 6)
            self.assertEqual(rows[0]["id"], panel.index)
            self.assertEqual(rows[0]["attributes"]["fields"], panel.fields)
            return {"saved_objects": rows[::-1]}

        panel.create_catalog = Mock(side_effect=submit)
        panel.provision_patterns()
        for mode in ("parcial", "duplicado", "error", "cambiado"):

            def fail(rows, case=mode):
                if case == "parcial":
                    rows.pop()
                elif case == "duplicado":
                    rows[-1] = rows[0]
                elif case == "error":
                    rows[0]["error"] = {"status": 403}
                else:
                    rows[0] = {**rows[0], "attributes": {"title": "incorrecto"}}
                return {"saved_objects": rows}

            panel.create_catalog.side_effect = fail
            with self.subTest(case=mode), self.assertRaises(PermissionError):
                panel.provision_patterns()

    def test_rechaza_el_fallo_de_cualquier_rama(self):
        for failure in ("manager", "frontend", "medicion"):

            def require(ok):
                if not ok:
                    raise PermissionError()

            iso = SimpleNamespace(
                require=require,
                run=Mock(return_value=b"192.0.2.1:1514"),
                start=Mock(),
                zabbix=Mock(),
            )
            a = SimpleNamespace(CYBER=True, stage=Mock(), setup_manager=Mock())
            lab = SimpleNamespace(sandbox=[], configure_probe=Mock())
            {"manager": a.setup_manager, "frontend": iso.zabbix, "medicion": lab.configure_probe}[
                failure
            ].side_effect = RuntimeError("ensayo")

            def file(path):
                result = MagicMock()
                result.read_text.return_value = {
                    "/etc/socl/entorno": "SOCL-Lab-v1",
                    "/var/ossec/etc/client.keys": "001 terminal-aula",
                }.get(path, "")
                result.exists.return_value = False
                result.is_file.return_value = True
                result.is_symlink.return_value = False
                return result

            with (
                self.subTest(failure=failure),
                patch.dict(sys.modules, {"aula_privada": a, "continuidad_privada": iso}),
                patch.object(linux_proxy, "Path", side_effect=file),
                patch.object(
                    linux_proxy, "os", SimpleNamespace(getpid=lambda: 1, geteuid=lambda: 0)
                ),
                self.assertRaisesRegex(RuntimeError, "ensayo"),
            ):
                linux_proxy.preparar(lab)
            self.assertFalse(hasattr(lab, "start_times"))
