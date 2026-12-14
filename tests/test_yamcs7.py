"""Contrato de Yamcs. Sin procesos, puertos, proveedores ni datos del laboratorio."""

import base64
import hashlib
import json
import secrets
import unittest
from pathlib import Path
from unittest.mock import Mock, patch
from xml.etree import ElementTree as ET

from integraciones.identidad import admin
from integraciones.ingenieria import xmldb
from integraciones.yamcs.avanzado import Centro, instancia
from integraciones.yamcs.avanzado.catalogo import GROUND, ROOT, diccionario, listas
from socl.avanzado.diccionario import COMANDOS, PARAMETROS
from tests.temporales import TemporaryDirectory

UID = "11111111-2222-3333-aaaa-555555555555"


class Catalogo(unittest.TestCase):
    def test_perfil_conservado_y_calidad(self):
        original = ET.fromstring(xmldb())
        xml = ET.fromstring(diccionario())
        for tag in ("SequenceContainer", "ParameterRefEntry"):
            self.assertEqual(
                [e.attrib for e in original.iterfind(".//{*}" + tag)],
                [e.attrib for e in xml.iterfind(".//{*}" + tag)],
            )
        fields = {p.get("name"): p for p in xml.findall(".//{*}ParameterSet/{*}Parameter")}
        old = {p.get("name") for p in original.findall(".//{*}ParameterSet/{*}Parameter")}
        self.assertEqual(set(fields) - old, set(GROUND))
        self.assertEqual(len(PARAMETROS), 138)
        for code in PARAMETROS:
            self.assertIn(code, fields)
            self.assertIn("Q_" + code, fields)
        for g in GROUND:
            props = fields[g].find("{*}ParameterProperties")
            self.assertEqual(props.get("dataSource"), "local")
        loss = xml.find('.//{*}IntegerParameterType[@name="DT_GND_LOSS"]//{*}WarningRange')
        self.assertEqual(loss.get("maxInclusive"), "0")

    def test_listas_sin_referencias_rotas(self):
        groups = listas()
        fields = {
            ROOT + p.get("name") for p in ET.fromstring(diccionario()).findall(".//{*}Parameter")
        }
        self.assertEqual(len(groups), 12)
        for group, paths in groups.items():
            self.assertTrue(paths, group)
            self.assertEqual(len(set(paths)), len(paths), group)
            self.assertFalse(set(paths) - fields, group)
        for code, spec in PARAMETROS.items():
            self.assertIn(ROOT + code, groups[spec["subsystem"]])

    def test_mandatos_argumentos_y_criticidad(self):
        xml = ET.fromstring(diccionario())
        self.assertIsNone(xml.find(".//{*}AlgorithmSet"))
        types = {t.get("name"): t for t in xml.find(".//{*}ArgumentTypeSet")}
        commands = {cmd.get("name"): cmd for cmd in xml.findall(".//{*}MetaCommand")}
        self.assertEqual(len(commands), 16)
        self.assertEqual(commands.keys(), COMANDOS.keys())
        for code, spec in COMANDOS.items():
            cmd = commands[code]
            critical = cmd.find('{*}DefaultSignificance[@consequenceLevel="critical"]')
            self.assertEqual(critical is not None, spec["critical"], code)
            args = {
                a.get("name"): types[a.get("argumentTypeRef")]
                for a in cmd.findall(".//{*}Argument")
            }
            self.assertEqual(args.keys(), spec["args"].keys())
            for field, meta in spec["args"].items():
                t = args[field]
                if meta["kind"] == "enum":
                    self.assertEqual(
                        [e.get("label") for e in t.findall(".//{*}Enumeration")],
                        list(meta["choices"]),
                    )
                elif meta["kind"] == "int":
                    r = t.find("{*}ValidRange")
                    self.assertEqual(
                        (int(r.get("minInclusive")), int(r.get("maxInclusive"))),
                        (meta["min"], meta["max"]),
                    )


class Local(unittest.TestCase):
    def setUp(self):
        tmp = instancia.ROOT / ".local/tmp"
        tmp.mkdir(exist_ok=True, parents=True)
        home = TemporaryDirectory(dir=tmp)
        self.addCleanup(home.cleanup)
        self.home = Path(home.name)
        self.enterContext(patch.object(instancia, "BASE", self.home))
        self.c = Centro(True)
        self.c.home = self.home / "verificacion-yamcs"
        self.c.run = "0123456789ab"
        self.c._channel = secrets.token_bytes(32)
        self.c.process = Mock()
        self.c.process.poll.return_value = None
        for d in ["pedidos", "aceptados", "acuse", "entrada"]:
            self.c._path(d).mkdir(parents=True)

    def request(self, args=None):
        cid = secrets.token_bytes(20)
        key = hashlib.sha256(cid).hexdigest()
        data = dict(
            id=key,
            run=self.c.run,
            cid=base64.b64encode(cid).decode(),
            uid=UID,
            args=args or {},
            code="SYS_QUERY",
            issued=135,
        )
        self.c._publish("pedidos/" + key + ".json", data)
        return key

    def test_identidad_del_ambito_correcto(self):
        with patch.object(admin, "request") as call:
            for host, mode in (("127.0.0.5", False), ("127.0.0.4", True)):
                with patch.object(admin, "HOST", host), self.assertRaises(ValueError):
                    instancia.identity(self.home, self.c.host, mode)
            call.assert_not_called()

    def test_clientes_de_ensayo_distintos(self):
        with (
            patch.object(
                admin, "request", side_effect=[[], None, [{"id": "1"}], [], None, [{"id": "2"}]]
            ) as request,
            patch.object(admin, "HOST", "127.0.0.5"),
            patch.object(instancia, "save"),
        ):
            for _ in range(2):
                instancia.identity(self.home, self.c.host, True)
        first, second = [c.args[2] for c in request.call_args_list if c.args[0] == "POST"]
        self.assertNotEqual(first["clientId"], second["clientId"])
        self.assertNotEqual(first["secret"], second["secret"])
        self.assertEqual(first["redirectUris"], ["http://127.0.0.9:18090/oidc-browser-callback"])
        for field in (
            "publicClient",
            "serviceAccountsEnabled",
            "directAccessGrantsEnabled",
            "implicitFlowEnabled",
        ):
            self.assertFalse(first[field])

    def test_canal_ligado_a_turno_ruta_y_contenido(self):
        c = self.c
        c._publish("original.json", {"n": 3})
        raw = c._path("original.json").read_bytes()
        c._path("copia.json").write_bytes(raw)
        with self.assertRaises(ValueError):
            c._read("copia.json")
        c._path("original.json").write_bytes(raw[:-2] + b"4}")
        with self.assertRaises(ValueError):
            c._read("original.json")
        c.run = "111111111111"
        path = c._path("original.json")
        path.parent.mkdir(parents=True)
        path.write_bytes(raw)
        with self.assertRaises(ValueError):
            c._read("original.json")

    def test_reentrega_hasta_acuse_y_estado_final(self):
        key = self.request()
        req = self.c.solicitudes()
        self.assertEqual(req[0]["id"], key)
        self.assertEqual(req, self.c.solicitudes())
        self.assertIsNone(self.c.ultimo(key))
        self.c.confirmar(key, "Solicitado", "Pendiente.")
        self.assertEqual([], self.c.solicitudes())
        self.assertFalse(self.c.ultimo(key)["final"])
        self.c.confirmar(key, "Verificado", "Confirmado.", True, True)
        self.assertEqual(
            self.c.ultimo(key),
            dict(estado="Verificado", detalle="Confirmado.", final=True, ok=True),
        )
        self.assertEqual(len(list(self.c._path("acuse").glob("*.json"))), 2)
        path = self.c._path("aceptados/" + key + ".json")
        path.write_bytes(path.read_bytes() + b" ")
        with self.assertRaises(ValueError):
            self.c.ultimo(key)

    def test_peticion_ajena_al_catalogo(self):
        key = self.request(dict(extra=True))
        self.assertEqual([], self.c.solicitudes())
        self.assertFalse(self.c.ultimo(key)["ok"])
        self.assertEqual(self.c.ultimo(key)["estado"], "Rechazado")

    def test_claves_y_respuestas_invalidas(self):
        key = self.request()
        for args in (
            (key, "A" * 36, ""),
            (key, "Hola mundo", ""),
            (key, "A", "x" * 161),
            ("../id", "A", ""),
            (key, "A", "", 1, True),
        ):
            with self.assertRaises(ValueError):
                self.c.confirmar(*args)
        for run in ("Etapa7", "../run", "C:\\otra", "a" * 13, None):
            with self.assertRaises(ValueError):
                self.c.iniciar(run)

    def test_habilitacion_transitoria(self):
        with self.assertRaises(ValueError):
            self.c.roles("monitor_socl", ["controller"])
        with patch("integraciones.yamcs.avanzado.time.time", return_value=50):
            self.c.roles(UID, ["controller", "engineer"])
            self.assertEqual(self.c._read("activos.json"), {UID: 350000})
        for roles in (
            ["controller", "observer"],
            ["director"],
            ["controller", "security"],
            ["controller", "director"],
            [],
        ):
            self.c.roles(UID, roles)
            self.assertFalse(self.c._read("activos.json"))

    def test_pulso_no_fabrica_telemetria(self):
        c = self.c
        with patch("integraciones.yamcs.avanzado.time.time", return_value=33):
            c.reloj(2000, False, True)
            self.assertEqual(
                c._read("reloj.json"), dict(now=2000, contact=False, service=True, stamp=33000)
            )
            self.assertFalse(c._path("avance.json").exists())
            self.assertFalse(list(c._path("entrada").iterdir()))
        for args in ((True,), (-1,), (1, 0, False), (2, True, "sí")):
            with self.assertRaises(ValueError):
                c.reloj(*args)
        with self.assertRaises(ValueError):
            c.api("http://localhost/api/links")

    def test_sesion_de_lectura_rotativa(self):
        def response(body, status=200):
            return Mock(status=status, read=lambda: json.dumps(body).encode())

        auth = response(dict(access_token="T1", refresh_token="R1", expires_in=60))
        renew = response(dict(access_token="T2", refresh_token="R2", expires_in=60))
        data = response(dict(links=[]))
        client = Mock()
        client.getresponse.side_effect = [auth, data, data, response({}, 401), renew, data]
        self.c._monitor = "prueba"
        with patch("integraciones.yamcs.avanzado.http.client.HTTPConnection", return_value=client):
            for _ in range(3):
                self.assertEqual(self.c.api("/api/links/austral"), {"links": []})
        calls = client.request.call_args_list
        self.assertEqual(
            [item.args[0] for item in calls], ["POST", "GET", "GET", "GET", "POST", "GET"]
        )
        self.assertIn("refresh_token=R1", calls[-2].args[2])
        self.assertNotIn("password", calls[-2].args[2])
        self.assertEqual(calls[-1].kwargs["headers"]["Authorization"], "Bearer T2")

    def test_yaml_sin_claves_en_claro(self):
        etc = self.c.home / "etc"
        etc.mkdir()
        cfg = dict(validation=True, key="ficticio-oidc", client="ensayo")
        keys = dict(
            channel="ficticio-canal", server="ficticio-servidor", monitor="ficticio-monitor"
        )
        instancia._config(self.c.home, self.c.host, self.c.run, cfg, keys)
        for path in etc.iterdir():
            self.assertNotIn(b"ficticio-", path.read_bytes())
        self.assertNotIn("key", json.loads((etc / "canal.json").read_bytes()))
        self.assertIn("127.0.0.9", (etc / "yamcs.yaml").read_text(encoding="utf-8"))
        self.assertIn("127.0.0.5", (etc / "security.yaml").read_text(encoding="utf-8"))
