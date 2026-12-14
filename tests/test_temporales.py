"""La espera acotada no silencia fallos de limpieza del laboratorio."""

import tempfile
import unittest
from unittest.mock import patch

from tests.temporales import TemporaryDirectory


class Limpieza(unittest.TestCase):
    def test_solo_reintenta_directorio_ocupado(self):
        busy = OSError()
        busy.winerror = 145
        directory = object.__new__(TemporaryDirectory)
        with (
            patch("tests.temporales.time.sleep") as wait,
            patch.object(tempfile.TemporaryDirectory, "cleanup", side_effect=[busy, None]) as clean,
        ):
            directory.cleanup()
            self.assertEqual(clean.call_count, 2)
            wait.assert_called_once()
        for error, calls in [(busy, 4), (PermissionError(), 1)]:
            with (
                patch("tests.temporales.time.sleep"),
                patch.object(tempfile.TemporaryDirectory, "cleanup", side_effect=error) as clean,
                self.assertRaises(type(error)),
            ):
                directory.cleanup()
            self.assertEqual(clean.call_count, calls)
