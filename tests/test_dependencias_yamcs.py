"""Estructura de instalación limpia y ubicación heredada del lector Yamcs."""

import hashlib
import unittest
from contextlib import ExitStack
from pathlib import Path
from unittest.mock import patch

from integraciones.yamcs import servidor
from integraciones.yamcs.instancia import ensayar
from tests.temporales import TemporaryDirectory


class Dependencias(unittest.TestCase):
    def setUp(self):
        stack = self.enterContext(ExitStack())
        self.local = Path(stack.enter_context(TemporaryDirectory())).resolve()
        self.actual = self.local / "etapa4/yamcs/dependencias"
        self.anterior = self.local / "etapa3"
        self.actual.mkdir(parents=True)
        self.archivo = self.anterior / "instancia" / servidor.ZIP
        self.data = {servidor.ZIP: b"paquete", "ecj.jar": b"compilador"}
        self.assertEqual(ensayar.SHA_ZIP, servidor.SHA_ZIP)
        self.assertEqual(ensayar.SHA_ECJ, servidor.SHA_ECJ)
        stack.enter_context(
            patch.multiple(
                ensayar,
                LOCAL=self.local,
                TOOLS=self.anterior,
                ARCHIVE=self.archivo,
                SHA_ZIP=hashlib.sha256(b"paquete").hexdigest(),
                SHA_ECJ=hashlib.sha256(b"compilador").hexdigest(),
            )
        )

    def test_aula_nueva_sin_etapa3(self):
        for name, blob in self.data.items():
            (self.actual / name).write_bytes(blob)
            self.assertEqual(ensayar.runtime_file(name), blob)
        self.assertFalse(self.anterior.exists())

    def test_heredada_y_abortar_si_actual_alterada(self):
        self.archivo.parent.mkdir(parents=True)
        for name, blob in self.data.items():
            older = self.archivo if name == servidor.ZIP else self.anterior / name
            older.write_bytes(blob)
            self.assertEqual(ensayar.runtime_file(name), blob)
            (self.actual / name).write_bytes(b"alterado")
            with self.assertRaisesRegex(ValueError, "SHA-256"):
                ensayar.runtime_file(name)

    def test_ausente_o_fuera_del_catalogo(self):
        for name in ("ecj.jar", servidor.ZIP, "../ecj.jar"):
            with self.assertRaises(ValueError):
                ensayar.runtime_file(name)
