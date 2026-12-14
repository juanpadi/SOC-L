"""Contratos del transporte de recuperación. No invocan WSL ni leen una misión."""

import gzip
import hashlib
import json
import subprocess
import unittest
from pathlib import Path
from unittest.mock import patch

from integraciones.continuidad import linux
from socl.ubicacion import en_unidad_local
from tests.temporales import TemporaryDirectory


class LinuxContinuidad(unittest.TestCase):
    def setUp(self):
        base = linux.HERE.parents[1] / ".local" / "tmp"
        self.assertTrue(en_unidad_local(base))
        self.assertEqual(base.resolve(), base)
        base.mkdir(parents=True, exist_ok=True)
        self.folder = Path(self.enterContext(TemporaryDirectory(dir=base)))
        self.enterContext(patch.object(linux, "BASE", self.folder))
        self.file = self.folder / "linux.tar.gz"
        self.payload = gzip.compress(b"marca de ensayo", mtime=0)
        self.sha = hashlib.sha256(self.payload).hexdigest()
        self.run = self.enterContext(patch.object(linux.subprocess, "run"))

    def test_destino_nuevo_privado(self):
        for path in (
            self.folder.parent / "linux.tar.gz",
            self.folder / "otro.gz",
            self.folder / "x" / ".." / "linux.tar.gz",
        ):
            with self.assertRaises(ValueError):
                linux.exportar(path)
        self.file.write_bytes(self.payload)
        with self.assertRaises(FileExistsError):
            linux.exportar(self.file)
        self.assertEqual(self.file.read_bytes(), self.payload)
        self.run.assert_not_called()

    def test_no_admite_otra_distribucion(self):
        with patch.object(linux, "WSL", ["wsl.exe"]):
            with self.assertRaises(ValueError):
                linux.exportar(self.file)
        self.assertFalse(self.file.exists())
        self.run.assert_not_called()

    def test_servicios_activos_o_interrupcion_descartan_parciales(self):
        def interrupted(cmd, **options):
            options["stdout"].write(self.payload)
            return subprocess.CompletedProcess(cmd, 42, stderr=b"privado")

        self.run.side_effect = interrupted
        with self.assertRaisesRegex(RuntimeError, "parada limpia") as error:
            linux.exportar(self.file)
        self.assertNotIn("privado", str(error.exception))
        self.assertFalse(self.file.exists())
        self.run.side_effect = TimeoutError()
        with self.assertRaises(TimeoutError):
            linux.exportar(self.file)
        self.assertFalse(self.file.exists())

    def test_transporte_binario_y_huella(self):
        def ok(cmd, **options):
            self.assertEqual(cmd[:3], ["wsl.exe", "-d", "SOCL-Lab"])
            options["stdout"].write(self.payload)
            return subprocess.CompletedProcess(cmd, 0)

        self.run.side_effect = ok
        report = linux.exportar(self.file)
        self.assertEqual(report["sha256"], self.sha)
        self.assertEqual(report["bytes"], len(self.payload))
        self.assertEqual(self.file.read_bytes(), self.payload)

    def test_alteracion_se_rechaza_antes_de_enviar(self):
        for invalid in (self.payload[:-1], b"texto previo" + self.payload):
            self.file.write_bytes(invalid)
            with self.assertRaises(ValueError):
                linux.restaurar(self.file, self.sha)
        self.run.assert_not_called()

    def test_ensayo_exige_aislamiento_y_lee_desde_el_primer_byte(self):
        def ok(cmd, **options):
            self.assertEqual(cmd[:3], ["wsl.exe", "-d", "SOCL-Lab"])
            shell = cmd[-3]
            for flag in ("--mount", "--net", "--pid", "--ipc", "--kill-child"):
                self.assertIn(flag, shell)
            self.assertEqual(options["stdin"].read(), self.payload)
            return subprocess.CompletedProcess(
                cmd, 0, stdout=json.dumps({"isolated": True}).encode()
            )

        self.run.side_effect = ok
        self.file.write_bytes(self.payload)
        self.assertTrue(linux.restaurar(self.file, self.sha)["isolated"])
