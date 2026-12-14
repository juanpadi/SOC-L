"""Casos offline de la interfaz local. Nunca invocan WSL, systemd ni APIs reales."""

import json
import re
import unittest
import xml.etree.ElementTree as ET
from pathlib import Path
from unittest.mock import Mock, patch

from integraciones.wazuh import control, ensayo
from tests.temporales import TemporaryDirectory


class Wazuh(unittest.TestCase):
    def test_plantilla_espera_solo_ante_503_inicial(self):
        with (
            patch.object(Path, "read_text", return_value='{"settings":{}}'),
            patch.object(control.ssl, "create_default_context"),
            patch.object(control, "claves", return_value={"admin": "prueba"}),
            patch.object(control.http.client, "HTTPSConnection") as conexion,
            patch.object(control.time, "sleep") as esperar,
            patch.object(control.indice, "pipeline", return_value={}),
            patch.object(control.indice, "verificar") as verificar,
        ):
            cliente = conexion.return_value
            cliente.getresponse.side_effect = [
                Mock(status=503),
                Mock(status=200, read=Mock(return_value=b"{}")),
                Mock(status=503),
            ]
            with self.assertRaisesRegex(control.ServicioNoDisponible, "HTTP 503"):
                control.preparar_indices()
            esperar.assert_called_once_with(10)
            verificar.assert_called_once_with(control.local, {})
            primero, segundo, siguiente = cliente.request.call_args_list
            self.assertEqual(primero.args, ("PUT", "/_template/wazuh"))
            self.assertEqual(primero, segundo)
            self.assertEqual(siguiente.args, ("PUT", control.indice.RUTA))

    def test_plantilla_falla_si_persiste_el_503_o_se_rechaza_el_acceso(self):
        for estado, intentos in ((503, 7), (401, 1), (403, 1)):
            with (
                self.subTest(estado=estado),
                patch.object(Path, "read_text", return_value='{"settings":{}}'),
                patch.object(control.ssl, "create_default_context"),
                patch.object(control, "claves", return_value={"admin": "prueba"}),
                patch.object(control.http.client, "HTTPSConnection") as conexion,
                patch.object(control.time, "sleep") as esperar,
            ):
                conexion.return_value.getresponse.return_value.status = estado
                with self.assertRaisesRegex(RuntimeError, f"HTTP {estado} en /_template/wazuh"):
                    control.preparar_indices()
                self.assertEqual(conexion.call_count, intentos)
                self.assertEqual(esperar.call_count, intentos - 1)

    def test_casos_y_reglas(self):
        reglas = {}
        for nombre in ("reglas.xml", "reglas_salud.xml"):
            for regla in ET.parse(ensayo.BASE / nombre).findall("rule"):
                reglas[regla.get("id")] = regla
        registros = [json.loads(f) for f in ensayo.datos("1" * 32).splitlines()]
        self.assertEqual(len(registros), 17)
        for fila in registros:
            self.assertEqual(fila["test_id"], "1" * 32)
            esperada = ensayo.ESPERADAS.get(fila["seq"])
            activas = [
                identificador
                for identificador, regla in reglas.items()
                if regla.findtext("if_sid") == "110710"
                and all(
                    re.fullmatch(c.text, fila.get(c.get("name"), ""))
                    for c in regla.findall("field")
                )
            ]
            self.assertEqual(activas, [esperada] if esperada else [])
        self.assertEqual(set(ensayo.ESPERADAS.values()), set(reglas) - {"110710"})

    def test_entrada_excluye_salud_ensayo_y_escrituras_parciales(self):
        fila = dict(socl_stream="socl.wazuh.v1", seq=43, kind="LOS")
        with TemporaryDirectory() as tmp:
            fichero = Path(tmp) / "wazuh.jsonl"
            fichero.write_bytes(b"")
            self.assertEqual(control.ultima_entrada(fichero), {})
            fichero.write_bytes(
                b"x" * 66000
                + b"\n"
                + json.dumps(fila).encode()
                + b"\n"
                + json.dumps(dict(fila, kind="SOCL HEALTH", seq=99)).encode()
                + b"\n"
                + ensayo.datos("b" * 32).encode()
                + b'[]\n{}\n{"seq":900'
            )
            self.assertEqual(control.ultima_entrada(fichero), fila)

    def test_estado_no_exige_alarma_para_confirmar_acceso(self):
        with (
            patch.object(control.subprocess, "run") as servicio,
            patch.object(
                control, "ultima_entrada", return_value={"archive_id": "f" * 32, "seq": 42}
            ),
            patch.object(control, "local") as https,
            patch.object(control, "buscar", return_value=[]) as buscar,
        ):
            servicio.return_value.stdout = "active\n" * 4
            estado = control.estado()
            self.assertTrue(estado["available"] and estado["connected"])
            self.assertIsNone(estado["received_at"])
            self.assertEqual(estado["input_seq"], 42)
            self.assertIsNone(estado["last_seq"])
            self.assertIn({"term": {"data.archive_id": "f" * 32}}, buscar.call_args.args[0])
            self.assertIn({"exists": {"field": "data.test_id"}}, buscar.call_args.kwargs["excluir"])
            https.side_effect = OSError("Conexión caída.")
            self.assertFalse(control.estado()["connected"])
            servicio.return_value.stdout = "active\nactive\nfailed\nactive\n"
            apagado = control.estado()
            self.assertFalse(apagado["connected"])
            self.assertFalse(apagado["services"]["filebeat"])
            self.assertIn("filebeat", apagado["error"])

    def test_estado_no_confunde_muestra_con_evento(self):
        evento = {
            "timestamp": "2026-12-13T03:39:56.964+0000",
            "rule": {"id": "110712"},
            "data": {"kind": "RECHAZO", "seq": "25"},
        }
        salud = {
            "timestamp": "2026-12-13T03:39:57.964+0000",
            "rule": {"id": "110715"},
            "data": {"kind": "SOCL HEALTH", "seq": "850"},
        }
        with (
            patch.object(control.subprocess, "run") as servicio,
            patch.object(control, "local"),
            patch.object(control, "ultima_entrada", return_value={"seq": 30}),
            patch.object(control, "buscar", side_effect=[[salud], [evento]]),
        ):
            servicio.return_value.stdout = "active\n" * 4
            estado = control.estado()
            self.assertEqual(estado["last_seq"], 25)
            self.assertEqual(estado["input_seq"], 30)
            self.assertEqual(estado["sample_seq"], 850)
            self.assertEqual(estado["received_at"], 1797133197964)

    def test_solo_entrada_autorizada(self):
        gestor = ET.parse(ensayo.BASE / "ossec.xml")
        self.assertEqual(
            [f.text for f in gestor.findall("localfile/location")],
            [str(control.ENTRADA.as_posix())],
        )
        self.assertEqual(gestor.findtext("auth/disabled"), "yes")
        self.assertEqual(gestor.findtext("active-response/disabled"), "yes")
        self.assertEqual(gestor.findtext("remote/local_ip"), "127.0.0.1")
        self.assertEqual(gestor.findtext("global/update_check"), "no")
        self.assertEqual(gestor.findtext('wodle[@name="syscollector"]/disabled'), "yes")
        self.assertEqual(gestor.findall("command"), [])
