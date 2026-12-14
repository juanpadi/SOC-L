"""Validaciones sin JVM, sin red y sin usar el directorio de datos del servidor."""

import base64
import io
import json
import unittest
from pathlib import Path
from unittest.mock import patch
from xml.etree import ElementTree as ET

from integraciones.yamcs import servidor as y
from socl.paquete import encode_tm
from tests.temporales import TemporaryDirectory
from tests.test_paquete import TM31, VECTOR


class ServidorYamcsTests(unittest.TestCase):
    def setUp(self):
        root = y._safe(y.BASE / "tmp")
        root.mkdir(parents=True, exist_ok=True)
        self.home = Path(self.enterContext(TemporaryDirectory(dir=root)))
        for name in ("tmp", "entrada", "lib", "etc", "classes"):
            (self.home / name).mkdir()

    def test_copias_cerradas_secuencia_igual_utc_y_reenvio(self):
        second = encode_tm(dict(TM31, seq=32))
        batch = VECTOR + second
        self.assertEqual(y.entregar(batch, self.home), 2)
        self.assertEqual(y.entregar(batch, self.home), 2)
        path = self.home / "entrada/0000000031-0000000032.bin"
        self.assertEqual(list(path.parent.iterdir()), [path])
        self.assertEqual(path.read_bytes(), batch)
        with self.assertRaises(ValueError):
            y.entregar(VECTOR + encode_tm(dict(TM31, seq=32, temp=40.0)), self.home)
        self.assertEqual(path.read_bytes(), batch)
        self.assertEqual(list((self.home / "tmp").iterdir()), [])

    def test_rechaza_sin_publicar_ni_parcialmente(self):
        for batch in (
            b"",
            bytearray(VECTOR),
            VECTOR[:-1],
            VECTOR + VECTOR,
            VECTOR + encode_tm(dict(TM31, seq=33)),
            VECTOR + b"x" * 76,
            encode_tm(dict(TM31, seq=2**31)),
        ):
            with self.subTest(length=len(batch)), self.assertRaises(ValueError):
                y.entregar(batch, self.home)
        self.assertFalse(any((self.home / "entrada").iterdir()))
        self.assertFalse(any((self.home / "tmp").iterdir()))

    def test_xtce_agrega_solo_tres_alarmas_sin_modificar_la_fuente(self):
        path = y.HERE.parent / "socl.xml"
        raw = path.read_bytes()
        tree = ET.fromstring(y._dictionary())
        self.assertEqual(path.read_bytes(), raw)
        self.assertEqual(len(tree.findall(".//{*}Parameter")), 29)
        self.assertEqual(len(tree.findall(".//{*}DefaultAlarm")), 3)
        self.assertEqual(tree.find(".//{*}EnumerationAlarm").get("enumerationLabel"), "SAFE")
        self.assertEqual(
            tree.find(".//*[@name='Temperatura']//{*}WarningRange").get("maxInclusive"), "38"
        )
        self.assertEqual(
            tree.find(".//*[@name='Reserva']//{*}CriticalRange").get("minExclusive"), "25"
        )
        self.assertIsNone(tree.find(".//{*}CommandMetaData"))
        for parent in tree.findall(".//{*}DefaultAlarm/.."):
            parent.remove(parent.find("{*}DefaultAlarm"))
        self.assertEqual(ET.tostring(tree), ET.tostring(ET.fromstring(raw)))

    def test_cuentas_propias_sin_secretos_en_configuracion_de_usuarios(self):
        key = y._users(self.home)
        data = json.loads((self.home / "acceso.json").read_bytes())
        self.assertEqual(set(data), {"consulta", "estado_socl", "firma"})
        self.assertEqual(len(set(data.values())), 3)
        self.assertEqual(y._users(self.home), key)
        text = (self.home / "etc/users.yaml").read_text()
        for secret in data.values():
            self.assertNotIn(secret, text)
        self.assertEqual(json.loads(text)["consulta"]["roles"], ["Consulta"])
        self.assertEqual(json.loads(text)["estado_socl"]["roles"], ["Estado"])

    def test_inventario_rechaza_archivos_adicionales_y_cambios(self):
        manifest = self.home / "instalado.json"
        lib = self.home / "lib/demo.jar"
        lib.write_bytes(b"solely for digest testing")
        manifest.write_text(json.dumps(y._fingerprints(self.home, {"lib/demo.jar"})))
        self.assertIn("lib/demo.jar", y._check_install(self.home))
        lib.write_bytes(b"changed")
        with self.assertRaises(ValueError):
            y._check_install(self.home)
        (self.home / "etc/config-extra.yaml").write_bytes(b"")
        with self.assertRaises(ValueError):
            y._fingerprints(self.home, {"lib/demo.jar"})

    def test_limites_de_ruta_y_origen(self):
        self.assertEqual(y._url(y.BASE), "http://127.0.0.2:18090")
        self.assertEqual(y._url(self.home), "http://127.0.0.2:18091")
        for path in (Path("C:/fuera"), y.BASE.parent, self.home / "..", Path("relativa")):
            with self.subTest(path=path), self.assertRaises(ValueError):
                y._safe(path)
        self.assertIsNone(y._NoRedirect().redirect_request(None))

    def test_get_local_sin_cookies_ni_proxy_ni_otros_destinos(self):
        (self.home / "acceso.json").write_text(json.dumps({"consulta": "de-prueba"}))
        with (
            patch.object(y, "pid", return_value=42),
            patch.object(y.urllib.request, "build_opener") as build,
        ):
            for path in ("http://example.invalid/api/user", "//example.invalid/api/", "/auth"):
                with self.assertRaises(RuntimeError):
                    y.api(path, self.home)
            with self.assertRaises(ValueError):
                y.api("/api/user", self.home, "firma")
            build.assert_not_called()
            build.return_value.open.return_value = io.BytesIO(b"{}")
            y.api("/api/user", self.home)
            req = build.return_value.open.call_args.args[0]
            self.assertEqual(req.get_method(), "GET")
            self.assertEqual(req.full_url, y._url(self.home) + "/api/user")
            self.assertEqual(build.call_args.args[0].proxies, {})
            self.assertFalse(req.has_header("Cookie"))
            self.assertEqual(
                base64.b64decode(req.get_header("Authorization").split()[1]), b"consulta:de-prueba"
            )

    def test_estado_separa_hora_simulada_de_recepcion(self):
        links = {"links": [{"name": "tm_socl", "status": "OK"}]}
        packet = {
            "sequenceNumber": 31,
            "generationTime": "2026-12-12T15:01:00Z",
            "receptionTime": "2026-12-12T15:01:01.123Z",
        }
        with patch.object(y, "api", side_effect=[links, {"packets": [packet]}]) as api:
            state = y.estado(self.home)
        self.assertTrue(state["available"] and state["connected"])
        self.assertEqual(state["last_seq"], 31)
        self.assertEqual(state["last_utc"], TM31["utc"])
        self.assertEqual(state["received_at"] - state["last_utc"], 1123)
        self.assertEqual({call.args[2] for call in api.call_args_list}, {"estado_socl"})

    def test_indisponible_o_sin_telemetria_no_inventa_recepcion(self):
        with patch.object(y.urllib.request, "build_opener") as opener:
            state = y.estado(self.home)
            opener.assert_not_called()
        self.assertFalse(state["available"] or state["connected"])
        self.assertIsNotNone(state["error"])
        with patch.object(y, "api", side_effect=[{"links": []}, {}]):
            empty = y.estado(self.home)
        self.assertTrue(empty["available"])
        self.assertFalse(empty["connected"])
        for key in ("last_seq", "last_utc", "received_at"):
            self.assertIsNone(empty[key])
        with patch.object(y, "api", side_effect=TimeoutError("privado")):
            error = y.estado(self.home)["error"]
        self.assertNotIn("privado", error)
