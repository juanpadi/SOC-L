"""Entrega audiovisual opcional. Cuando se incluye debe poder usarse completa."""

import unittest
from html.parser import HTMLParser
from pathlib import Path

from scripts.informe9 import LESSONS, tutorials
from tests.temporales import TemporaryDirectory


class Links(HTMLParser):
    def __init__(self):
        super().__init__()
        self.links = []

    def handle_starttag(self, name, attrs):
        if name == "a":
            self.links.append(dict(attrs)["href"])


class Lessons(unittest.TestCase):
    def setUp(self):
        self.folder = Path(self.enterContext(TemporaryDirectory())) / "tutoriales"

    def test_ausencia_explicita(self):
        self.assertIn("por separado", tutorials(self.folder))

    def test_no_omite_un_subtitulo_faltante_o_vacio(self):
        self.folder.mkdir()
        for key, _ in LESSONS:
            for ext in (".mp4", ".md", ".vtt"):
                (self.folder / (key + ext)).write_bytes(b"contenido de prueba")
        parser = Links()
        parser.feed(tutorials(self.folder))
        self.assertEqual(len(parser.links), 12)
        self.assertCountEqual([self.folder.parent / p for p in parser.links], self.folder.iterdir())
        item = next(self.folder.glob("*.vtt"))
        item.write_bytes(b"")
        with self.assertRaises(ValueError):
            tutorials(self.folder)
        item.unlink()
        with self.assertRaises(ValueError):
            tutorials(self.folder)
