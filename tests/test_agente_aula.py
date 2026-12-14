"""Descarga del agente del aula. Sin red, privilegios ni paquetes reales."""

import hashlib
import subprocess
import unittest
from pathlib import Path
from unittest.mock import patch

from integraciones.tierra import entorno
from tests.temporales import TemporaryDirectory


class AgenteAula(unittest.TestCase):
    def setUp(self):
        tmp = entorno.ROOT / ".local" / "tmp"
        tmp.mkdir(parents=True, exist_ok=True)
        base = Path(self.enterContext(TemporaryDirectory(dir=tmp)))
        self.folder = base / "paquetes"
        self.folder.mkdir()
        self.enterContext(patch.object(entorno, "BASE", base))
        self.enterContext(patch.object(entorno, "private", side_effect=lambda p: p))
        self.enterContext(patch.object(entorno, "SHA", hashlib.sha512(b"prueba").hexdigest()))
        self.curl = self.enterContext(patch.object(entorno.subprocess, "run"))

    def test_descarga_protegida_y_segunda_lectura_sin_red(self):
        def fetch(args, **kw):
            self.assertTrue(args[0].is_absolute())
            self.assertEqual(args[0].name, "curl.exe")
            self.assertEqual(args[1:4], ["-q", "--proto", "=https"])
            self.assertNotIn("--insecure", args)
            self.assertNotIn("-k", args)
            self.assertEqual(args[args.index("--max-redirs") + 1], "0")
            self.assertEqual(args[-1], entorno.URL)
            self.assertTrue(kw["check"])
            self.assertEqual(Path(kw["stdout"].name).parent, self.folder)
            kw["stdout"].write(b"prueba")

        self.curl.side_effect = fetch
        target = entorno.agent()
        self.assertEqual(target, self.folder / entorno.AGENT)
        self.assertEqual(entorno.agent(), target)
        target.write_bytes(b"alterado")
        with self.assertRaisesRegex(ValueError, "incompatible"):
            entorno.agent()
        self.curl.assert_called_once()

    def test_rechaza_descarga_incompleta_y_fallo_tls(self):
        self.curl.side_effect = subprocess.CalledProcessError(60, "curl.exe")
        with self.assertRaises(subprocess.CalledProcessError):
            entorno.agent()
        self.assertEqual(list(self.folder.iterdir()), [])
        self.curl.side_effect = lambda *a, **kw: kw["stdout"].write(b"parcial")
        with self.assertRaisesRegex(ValueError, "no autenticado"):
            entorno.agent()
        self.assertEqual(list(self.folder.iterdir()), [])
