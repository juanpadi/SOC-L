"""Ensayos aislados. Ningún usuario, proveedor de identidad, navegador o WSL real."""

import hashlib
import io
import json
import secrets
import unittest
import zipfile
from contextlib import nullcontext
from pathlib import Path
from unittest.mock import Mock, patch

from integraciones import identidad
from scripts import identidad_aula as aula
from socl.avanzado import acceso
from tests.temporales import TemporaryDirectory


class Alta(unittest.TestCase):
    def setUp(self):
        self.home = Path(self.enterContext(TemporaryDirectory()))
        self.alias = "practica-inicial"
        self.clave = secrets.token_urlsafe(24)
        self.roles = aula.INDIVIDUAL
        self.user = None
        self.groups = []
        self.sessions = []
        self.factors = []
        self.enforced = True
        self.msg = []
        self.accounts = iter([(self.alias, self.roles, self.clave), None])
        self.access = acceso.Access.__new__(acceso.Access)
        self.access.folder = self.home
        self.access.audit = Mock()
        self.enterContext(patch.dict(aula.os.environ, {"SOCL_VALIDACION_ESSENTIAL": ""}))
        self.mock(aula, "private", side_effect=lambda p: p)
        self.mock(aula, "exclusive", return_value=nullcontext())
        self.mock(aula, "secure", side_effect=lambda p: p)
        self.mock(aula, "reservation", return_value=self.home / "reserva")
        self.client = self.mock(aula, "client_setup")
        self.mock(aula.sesion, "Federated", return_value=self.access)
        self.mock(aula.sesion, "save", side_effect=lambda p, d: p.write_text(json.dumps(d)))
        self.mock(aula.sesion, "read", side_effect=lambda p: json.loads(p.read_bytes()))
        self.mock(acceso, "secure", side_effect=lambda p: p)
        for fn in ("protect", "recover"):
            self.mock(acceso, fn, side_effect=lambda b, key: b)
        self.mock(aula.procesos, "running", return_value=True)
        self.mock(identidad, "ready", return_value=True)
        self.mock(aula.cuentas, "_check_local")
        self.mock(aula.admin, "find", side_effect=lambda name: self.user)
        self.create = self.mock(aula.admin, "create", side_effect=self.create_user)
        self.mock(aula.admin, "request", side_effect=self.api)
        self.samba = self.mock(aula, "_samba")

    def mock(self, target, key, **kwargs):
        return self.enterContext(patch.object(target, key, **kwargs))

    def create_user(self, alias, groups, password):
        self.assertFalse(groups)
        self.assertEqual(password, self.clave)
        self.assertIsNone(self.user)
        self.user = dict(
            id="usuario-1", username=alias, enabled=True, requiredActions=["CONFIGURE_TOTP"]
        )
        return self.user["id"]

    def api(self, method, route):
        if (method, route) == ("GET", ""):
            return {"browserFlow": "socl-mfa"}
        if (method, route) == ("GET", "/authentication/flows/socl-mfa/executions"):
            return [
                {"level": 1, "requirement": "REQUIRED"},
                {
                    "providerId": "auth-otp-form",
                    "requirement": "REQUIRED" if self.enforced else "DISABLED",
                },
            ]
        group = dict(id="turno", path="/socl-turno")
        if (method, route) == ("GET", "/groups"):
            return [group]
        base = "/users/usuario-1"
        if method == "GET":
            return {
                base + "/credentials": self.factors,
                base + "/groups": self.groups,
                base + "/sessions": self.sessions,
            }[route]
        if (method, route) == ("POST", base + "/logout"):
            self.sessions = []
        elif (method, route) == ("PUT", base + "/groups/turno"):
            self.assertEqual(self.sessions, [])
            self.assertEqual(self.factors, [{"type": "otp"}])
            self.groups.append(group)
        else:
            self.fail("Operación ajena al alta")

    def activate(self, alias, url):
        self.assertEqual(alias, self.alias)
        self.assertEqual(url, identidad.ISSUER + "/account/")
        self.assertEqual(self.groups, [])
        self.sessions = [{"id": "cuenta"}]
        self.user["requiredActions"] = []
        self.factors = [{"type": "otp"}]
        return True

    def install(self, mfa=None, samba=False):
        aula.configurar(
            self.msg.append, lambda: next(self.accounts), mfa or self.activate, samba=samba
        )

    def test_alta_unica_con_mfa_sin_credenciales_en_progreso(self):
        self.install()
        self.install()
        self.create.assert_called_once()
        self.samba.assert_not_called()
        self.assertEqual(
            self.access.resolve(self.user["id"], "turno")[1], ["controller", "analyst"]
        )
        self.assertNotIn(self.clave, str(self.msg))
        for name in self.home.iterdir():
            self.assertNotIn(self.clave.encode(), name.read_bytes())

    def test_pausa_sin_permisos_y_reanudacion_por_uid(self):
        with self.assertRaises(aula.Pausa):
            self.install(lambda *a: False)
        self.assertEqual(self.groups, [])
        self.assertFalse(list(self.home.glob("*.dpapi")))
        self.install(samba=True)
        self.samba.assert_called_once()
        self.create.assert_called_once()

    def test_un_clic_no_sustituye_al_segundo_factor(self):
        with self.assertRaisesRegex(aula.Pausa, "segundo factor"):
            self.install(lambda *a: True)
        self.assertFalse(self.groups)
        self.assertFalse(list(self.home.glob("*.dpapi")))

    def test_un_flujo_debil_no_permite_altas(self):
        self.enforced = False
        with self.assertRaises(aula.Pausa):
            self.install()
        self.create.assert_not_called()
        self.client.assert_not_called()

    def test_no_adopta_una_cuenta_ajena(self):
        self.user = {"id": "otro"}
        with self.assertRaisesRegex(aula.Pausa, "ocupado"):
            self.install()
        self.create.assert_not_called()

    def test_no_modifica_uid_reemplazado_durante_la_pausa(self):
        with self.assertRaises(aula.Pausa):
            self.install(lambda *a: False)
        self.user["id"] = "otro"
        with self.assertRaisesRegex(aula.Pausa, "cambió"):
            self.install()
        self.assertFalse(self.groups)

    def test_no_restaura_permisos_retirados(self):
        self.install()
        self.groups = []
        with self.assertRaisesRegex(aula.Pausa, "cambió"):
            self.install()
        self.assertFalse(self.groups)

    def test_cerrar_el_dialogo_no_finaliza_las_altas(self):
        self.accounts = iter([()])
        with self.assertRaisesRegex(aula.Pausa, "pausó"):
            self.install()
        self.assertFalse(list(self.home.iterdir()))

    def test_no_hay_acceso_sin_cuenta(self):
        self.accounts = iter([None])
        with self.assertRaisesRegex(aula.Pausa, "identidad"):
            self.install()

    def test_no_combina_puestos_reservados(self):
        for role in ("security+controller", "director+analyst", "instructor+observer"):
            with self.assertRaises(aula.Pausa):
                aula._datos(self.alias, role, self.clave)
        for alias in ("rescate-administracion", "aula-observacion", "operador"):
            with self.assertRaises(aula.Pausa):
                aula._datos(alias, "security", self.clave)


class Directorio(unittest.TestCase):
    def test_directorio_sin_iniciar_si_el_volumen_no_es_propio(self):
        with (
            patch.object(aula.directorio, "owner", side_effect=ValueError),
            patch.object(aula.linux, "check_guest") as check_guest,
        ):
            with self.assertRaises(ValueError):
                aula._samba()
            check_guest.assert_not_called()

    def test_libera_solo_el_soporte_propio_aun_si_falla_la_descarga(self):
        for busy in (True, False):
            with (
                patch.object(aula.directorio, "owner"),
                patch.object(aula.linux, "check_guest"),
                patch.object(aula.procesos, "running", return_value=busy),
                patch.object(aula.procesos, "start") as start,
                patch.object(aula.procesos, "stop") as stop,
                patch.object(aula.directorio, "prepare", side_effect=OSError),
                self.assertRaises(OSError),
            ):
                aula._samba()
            self.assertEqual(start.called, not busy)
            self.assertEqual(stop.called, not busy)


class Descargas(unittest.TestCase):
    def setUp(self):
        self.root = Path(self.enterContext(TemporaryDirectory()))
        self.enterContext(patch.object(identidad, "BASE", self.root))
        self.dest = self.root / "paquete" / "ejemplo.txt"

    def test_descarga_interrumpida_no_deja_paquete_invalido(self):
        blob = secrets.token_bytes(17)
        url = "https://example.invalid/paquete.zip"
        digest = hashlib.sha256(blob).hexdigest()
        with patch.object(
            identidad.urllib.request,
            "urlopen",
            side_effect=[io.BytesIO(blob[:5]), io.BytesIO(blob)],
        ):
            with self.assertRaises(ValueError):
                identidad._download(url, digest)
            self.assertFalse(list(self.root.iterdir()))
            self.assertEqual(identidad._download(url, digest).read_bytes(), blob)

    def test_no_publica_extraccion_parcial(self):
        archive = self.root / "prueba.zip"
        for name in ("paquete/incompleto.txt", "otro/prueba.txt"):
            with zipfile.ZipFile(archive, "w") as z:
                z.writestr(name, b"ejemplo")
            with self.assertRaises(ValueError):
                identidad._extract(archive, self.dest)
            self.assertFalse(self.dest.parent.exists())
        with zipfile.ZipFile(archive, "w") as z:
            z.writestr("paquete/ejemplo.txt", b"ejemplo")
        identidad._extract(archive, self.dest)
        self.assertEqual(self.dest.read_bytes(), b"ejemplo")
