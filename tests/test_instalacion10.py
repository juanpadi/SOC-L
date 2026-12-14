"""No descargan nada ni ejecutan herramientas de instalación."""

import json
import os
import subprocess
import unittest
from unittest.mock import Mock, patch

from scripts import instalador, requisitos


@unittest.skipUnless(os.name == "nt", "Comprobador de Windows")
class Instalacion(unittest.TestCase):
    def estado(
        self,
        node=True,
        ready=False,
        pip="25.2",
        missing=None,
        node_version="26.15.0",
        venv_version="3.12.16",
    ):
        def exists(path):
            if path == requisitos.ROOT / ".venv/pyvenv.cfg":
                return ready
            if path == missing:
                return False
            if requisitos.LOCAL in path.parents:
                return False
            if requisitos.ROOT / "node_modules" in path.parents or path == requisitos.PYTHON:
                return ready
            return True

        def version(args):
            if "-p" in args:
                return node_version
            if "-S" in args:
                return venv_version
            if "import sys,flask" in args[-1]:
                return "1.0"
            return pip

        with (
            patch.object(requisitos, "environment_exists", return_value=ready),
            patch.object(requisitos, "npm_version", return_value="11.21.3" if node else None),
            patch.object(requisitos, "writable", return_value=True),
            patch.object(requisitos, "available", side_effect=exists),
            patch.object(requisitos, "version", side_effect=version),
            patch.object(requisitos, "tool", side_effect=lambda n: n if node else None),
            patch.object(
                requisitos,
                "platform",
                return_value={
                    "windows_build": 0,
                    "cpu_logicas": 4,
                    "ram_gib": 8,
                    "ram_libre_gib": 3,
                    "disco_libre_gib": 15,
                    "wsl_ejecutable": False,
                    "virtualizacion_indicada": False,
                },
            ),
        ):
            return requisitos.inspect()

    def test_academia_no_depende_de_pip_node_o_wsl(self):
        info = self.estado(node=False, pip=None)
        self.assertTrue(info["academia"])
        self.assertFalse(info["instalar"])
        self.assertFalse(info["esencial"])
        self.assertNotIn(str(requisitos.ROOT), json.dumps(info) + requisitos.explain(info))

    def test_instalador_y_essential_tienen_estados_separados(self):
        self.assertTrue(self.estado()["instalar"])
        self.assertFalse(self.estado()["esencial"])
        self.assertFalse(self.estado(pip="22.2")["instalar"])
        info = self.estado(ready=True, node=False)
        self.assertTrue(info["esencial"])
        self.assertFalse(any(info["archivos_profesionales"].values()))

    def test_no_copia_diagnosticos_de_terceros(self):
        problem = b"opaque_private_text"
        with patch.object(subprocess, "run", return_value=Mock(stdout=problem)):
            self.assertIsNone(requisitos.version(["utilidad"]))
        for msg in (problem, problem + b" EINTEGRITY", problem + b" EACCES"):
            self.assertNotIn(problem.decode(), instalador.diagnosis(msg))

    def test_esencial_requiere_los_recursos_del_lanzador(self):
        for asset in (
            "openmct/dist/espressoTheme.css",
            "@fontsource/ibm-plex-mono/files/ibm-plex-mono-latin-500-normal.woff2",
        ):
            with self.subTest(asset=asset):
                missing = requisitos.ROOT / "node_modules" / asset
                info = self.estado(ready=True, missing=missing)
                self.assertFalse(info["recursos_web"])
                self.assertFalse(info["esencial"])
                self.assertTrue(info["academia"])

    def test_versiones_con_parches_y_sin_preliminares(self):
        for version in ("3.12.10", "3.12.15", "3.12.16rc1", "3.13.0", "3.12", None):
            self.assertFalse(requisitos.compatible(version, requisitos.PYTHON_MIN, 2))
        for version in ("3.12.16", "3.12.17"):
            self.assertTrue(requisitos.compatible(version, requisitos.PYTHON_MIN, 2))
        for version in ("26.13.1", "26.14.99", "26.15.0-rc.1", "27.0.0", None):
            info = self.estado(ready=True, node_version=version)
            self.assertFalse(info["instalar"])
            self.assertTrue(info["esencial"])
        self.assertTrue(self.estado(ready=True, node_version="26.15.1")["instalar"])

    def test_entorno_anterior_no_se_reutiliza(self):
        info = self.estado(ready=True, venv_version="3.12.10")
        self.assertTrue(info["entorno_antiguo"])
        self.assertFalse(info["instalar"] or info["esencial"] or info["academia"])
        self.assertIn(".venv", requisitos.explain(info))

    def test_python_rechazado_no_carga_site(self):
        with (
            patch.object(requisitos, "python_ok", return_value=False),
            patch.object(requisitos, "version") as probe,
            patch.object(requisitos, "tool", return_value=None),
            patch.object(requisitos, "venv_ok", return_value=False),
        ):
            self.assertFalse(requisitos.inspect()["instalar"])
            probe.assert_not_called()

    def test_rechaza_npm_ajeno_al_node_validado(self):
        with patch.object(requisitos, "available", return_value=False):
            self.assertIsNone(requisitos.npm_version("sin_cli/node.exe"))
        with (
            patch.object(requisitos, "node_version", return_value="26.13.1"),
            self.assertRaises(ValueError),
        ):
            requisitos.checked_node()

    def test_conserva_bloqueos_y_verificacion_final(self):
        node = "runtime/node.exe"
        tasks = instalador.steps(node)
        pip = tasks[1][1]
        self.assertIn("--require-hashes", pip)
        self.assertIn("--only-binary=:all:", pip)
        npm = tasks[3][1]
        self.assertEqual(npm[:3], [node, str(requisitos.npm_cli(node)), "ci"])
        self.assertIn("--ignore-scripts", npm)
        self.assertIn("--no-audit", npm)
        self.assertEqual(tasks[-1][1][-1], "esencial")
