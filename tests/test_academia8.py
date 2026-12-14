"""Material público de SOCL Academy y correspondencia de los subtítulos, sin red."""

import json
import re
import struct
import subprocess
import unittest
from pathlib import Path
from urllib.parse import urlparse

from scripts.requisitos import checked_node

ROOT = Path(__file__).resolve().parents[1]
DOCS = ROOT / "docs/etapa8/academia"
TRACKS = {
    "F": ("Fundamentos", 4),
    "M": ("Operaciones de misión", 6),
    "T": ("Ingeniería terrestre", 5),
    "C": ("Ciberseguridad espacial", 5),
}


class Academia(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        source = """
          global.window = {};
          require('./socl/campus/web/academia.js');
          process.stdout.write(JSON.stringify(window.ACADEMY));
        """
        cls.content = json.loads(subprocess.check_output([checked_node(), "-e", source], cwd=ROOT))
        cls.modules = cls.content["es"]

    def test_programa_y_autoevaluacion(self):
        self.assertIn("en", self.content)
        self.assertIsInstance(self.content["en"], list)
        expected = [
            (f"{key}{i:02}", name) for key, (name, n) in TRACKS.items() for i in range(1, n + 1)
        ]
        self.assertEqual([(m["id"], m["track"]) for m in self.modules], expected)
        self.assertEqual(len({m["question"] for m in self.modules}), len(expected))
        for item in self.modules:
            with self.subTest(module=item["id"]):
                for key in (
                    "title",
                    "purpose",
                    "requires",
                    "theory",
                    "glossary",
                    "practice",
                    "question",
                    "feedback",
                    "errors",
                ):
                    self.assertIsInstance(item[key], str)
                    self.assertTrue(item[key].strip())
                options = item["options"]
                self.assertEqual(len(options), 3)
                self.assertEqual(len(set(options)), 3)
                self.assertTrue(all(x.strip() for x in options))
                self.assertIs(type(item["answer"]), int)
                self.assertIn(item["answer"], range(len(options)))
                self.assertTrue(item["sources"])
                for ref in item["sources"]:
                    self.assertTrue(ref["name"].strip())
                    url = urlparse(ref["url"])
                    self.assertEqual(url.scheme, "https")
                    self.assertTrue(url.hostname)
                    self.assertFalse(url.username or url.password or url.query)
                self.assertNotRegex(
                    json.dumps(item),
                    r"(?i)(?:127\.0\.|#inicio=|/api/docente|/instructor|\.dpapi|[a-z]:\\\\)",
                )

    def test_capturas_presentes(self):
        images = {m["image"] for m in self.modules}
        for name in images:
            with self.subTest(image=name):
                self.assertRegex(name, r"^[a-z0-9-]+\.png$")
                file = DOCS / "capturas" / name
                self.assertEqual(file.resolve(), file)
                with file.open("rb") as f:
                    head = f.read(24)
                self.assertEqual(head[:8], b"\x89PNG\r\n\x1a\n")
                width, height = struct.unpack(">II", head[16:24])
                self.assertGreaterEqual(width, 640)
                self.assertGreaterEqual(height, 360)

    def test_prerrequisitos_y_cobertura(self):
        known = set()
        for item in self.modules:
            refs = set(re.findall(r"\b[FMTC]\d\d\b", item["requires"]))
            self.assertTrue(refs <= known, (item["id"], refs - known))
            known.add(item["id"])
        lessons = {
            k: " ".join(
                json.dumps(m, ensure_ascii=False) for m in self.modules if m["id"].startswith(k)
            ).lower()
            for k in TRACKS
        }
        for key, topics in {
            "F": ["instalar", "servicio", "autenticación", "órbita", "subsistema"],
            "M": [
                "telemetría",
                "telecomando",
                "yamcs",
                "open mct",
                "planificación",
                "contacto",
                "carga útil",
                "procedimiento",
                "contingencia",
                "relevo",
            ],
            "T": [
                "linux",
                "red",
                "receptor",
                "zabbix",
                "diagnóstico",
                "recuperación",
                "continuidad",
            ],
            "C": [
                "active directory",
                "samba",
                "keycloak",
                "wazuh",
                "integridad",
                "incidentes",
                "riesgo",
                "ejercicio integral",
            ],
        }.items():
            for word in topics:
                with self.subTest(track=key, topic=word):
                    self.assertIn(word, lessons[key], f"Falta el tema {word}")

    def test_diez_guiones_con_transcripcion_literal_y_subtitulos(self):
        text = " ".join((DOCS / "tutoriales.md").read_text("utf8").split())
        files = sorted((DOCS / "subtitulos").glob("*.vtt"))
        self.assertEqual(len(files), 10)
        for n, file in enumerate(files, 1):
            with self.subTest(track=file.name):
                self.assertTrue(file.name.startswith(f"{n:02}-"))
                self.assertIn(f"(subtitulos/{file.name})", text)
                header, *cues = file.read_text("utf8").strip().split("\n\n")
                self.assertEqual(header, "WEBVTT")
                self.assertEqual(len(cues), 8)
                script = []
                for i, cue in enumerate(cues):
                    number, timing, *lines = cue.splitlines()
                    self.assertEqual(number, str(i + 1))
                    self.assertEqual(timing, f"00:00:{6 * i:02}.000 --> 00:00:{6 * i + 6:02}.000")
                    self.assertIn(len(lines), (1, 2))
                    self.assertTrue(all(0 < len(line) <= 42 for line in lines))
                    script.extend(lines)
                self.assertIn(" ".join(script), text)
