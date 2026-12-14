"""Decisiones del asistente sin WSL, administración ni conexiones."""

import unittest
from unittest.mock import Mock, call, patch

from scripts import asistente as app
from scripts import plataforma_aula as host


class Plataforma(unittest.TestCase):
    def setUp(self):
        self.info = {
            "academia": True,
            "esencial": True,
            "entorno": True,
            "python_x64": True,
            "equipo": {"windows_build": 26300, "ram_libre_gib": 12, "disco_libre_gib": 50},
        }
        self.ps = self.enterContext(patch.object(host, "powershell"))
        self.platform = self.enterContext(
            patch.object(
                host, "plataforma", return_value={"vmp": True, "vm": True, "hypervisor": True}
            )
        )
        self.version = self.enterContext(patch.object(host, "wsl_version", return_value="2.7.12.0"))
        self.enterContext(patch.object(host.Path, "is_file", return_value=True))
        self.confirmar = Mock(return_value=False)
        self.run = lambda: host.preparar_wsl(Mock(), self.confirmar)

    def test_ready_does_not_elevate(self):
        self.run()
        self.ps.assert_not_called()
        self.confirmar.assert_not_called()

    def test_nested_unavailable(self):
        self.platform.return_value = {"vmp": False, "vm": False, "hypervisor": False}
        with self.assertRaisesRegex(host.Pausa, "anidada"):
            self.run()
        self.ps.assert_not_called()
        self.confirmar.assert_not_called()

    def test_declined(self):
        self.platform.return_value["vmp"] = False
        with self.assertRaisesRegex(host.Pausa, "pendiente"):
            self.run()
        self.confirmar.assert_called_once_with()
        self.ps.assert_not_called()

    def test_install_and_stop_until_reboot(self):
        self.version.return_value = None
        self.confirmar.return_value = True
        self.ps.return_value.returncode = 3010
        with self.assertRaisesRegex(host.Pausa, "reiniciá"):
            self.run()
        self.ps.assert_called_once_with(host.INSTALAR, 1800)
        self.assertIn("'--install','--no-distribution'", host.INSTALAR)
        self.assertNotIn("Restart-Computer", host.INSTALAR)
        self.assertNotIn("ExecutionPolicy", host.INSTALAR)

    def test_windows_refused(self):
        self.version.return_value = None
        self.confirmar.return_value = True
        self.ps.return_value.returncode = 5
        with self.assertRaisesRegex(host.Pausa, "permiso"):
            self.run()

    def test_conflicts_only_for_new_classroom(self):
        with patch.object(host, "conflictos", return_value=["Yamcs (18090)"]) as check:
            with self.assertRaisesRegex(host.Pausa, "18090"):
                host.requisitos(self.info, False)
            host.requisitos(self.info, True)
            check.assert_called_once_with()

    def test_short_resources(self):
        for key in ("ram_libre_gib", "disco_libre_gib"):
            with (
                self.subTest(key=key),
                patch.dict(self.info["equipo"], {key: 3}),
                self.assertRaises(host.Pausa),
            ):
                host.requisitos(self.info, False)

    def test_kernel_version(self):
        self.version.return_value = "0.66.5.0"
        with self.assertRaisesRegex(host.Pausa, "systemd"):
            self.run()
        self.ps.assert_not_called()


class Instalacion(unittest.TestCase):
    def setUp(self):
        self.original = app.ejecutar
        self.run = self.enterContext(patch.object(app, "ejecutar"))
        self.info = {"academia": True, "instalar": True, "entorno_antiguo": False, "esencial": True}
        self.verify = self.enterContext(
            patch.object(app.requisitos, "inspect", return_value=self.info)
        )

    def test_academy_only(self):
        app.base("Academia", Mock())
        self.run.assert_not_called()

    def test_node_and_essential(self):
        self.verify.side_effect = [self.info, dict(self.info, esencial=False), self.info]
        app.base("Cyber Range", Mock())
        self.assertEqual(
            self.run.call_args_list,
            [call(r".\Preparar.cmd", "esencial"), call(r".\Instalar.cmd", "interno")],
        )

    def test_preserve_older_env(self):
        self.info["entorno_antiguo"] = True
        with self.assertRaises(host.Pausa):
            app.base("Essential", Mock())
        self.run.assert_not_called()

    def test_resume_preserves_installed_essential(self):
        app.base("Operations", Mock())
        self.run.assert_called_once_with(r".\Preparar.cmd", "esencial")

    def test_catalog_only(self):
        with self.assertRaises(host.Pausa):
            app.base("nuevo", Mock())
        self.run.assert_not_called()

    def test_no_password_in_worker_output(self):
        with patch.object(
            app.subprocess, "run", return_value=Mock(returncode=1, stdout=b"contenido sensible")
        ):
            with self.assertRaises(host.Pausa) as err:
                self.original(r".\Preparar.cmd", "esencial")
            self.assertNotIn("contenido sensible", str(err.exception))
