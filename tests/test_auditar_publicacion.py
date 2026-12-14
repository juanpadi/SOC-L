"""Ejercicios locales con datos sintéticos. No se inspeccionan cuentas ni perfiles."""

import json
import os
import shutil
import subprocess
import sys
import unittest
from pathlib import Path
from zlib import crc32

from scripts import auditar_publicacion as audit
from tests.temporales import TemporaryDirectory

ROOT = Path(__file__).resolve().parents[1]


def png(*chunks):
    result = bytearray(b"\x89PNG\r\n\x1a\n")
    for kind, body in chunks:
        result.extend(len(body).to_bytes(4, "big"))
        result.extend(kind + body)
        result.extend(crc32(kind + body).to_bytes(4, "big"))
    return bytes(result)


class Publicacion(unittest.TestCase):
    def test_rutas_y_formatos(self):
        for path in (
            "../otro.py",
            ".local/a.json",
            ".env.local",
            "web/profile.db",
            "a.bak",
            "a.dpapi",
            "logs/datos.txt",
            "a.mp4",
            "sesion.json",
            "datos.jsonl",
        ):
            with self.subTest(path=path):
                self.assertIsNotNone(audit.route(path))
        for path in ("a.py", "subcarpeta/Canción.md", "integraciones/wazuh/logtest.jsonl"):
            self.assertIsNone(audit.route(path))
        for data in (b"PK\x03\x04", b"SQLite format 3\0", b"\x7fELF", b"b\0c", b"\xff"):
            self.assertTrue(list(audit.payload("falso.md", data)))
        self.assertTrue(list(audit.payload("ico.ico", b"no aprobado")))
        self.assertTrue(list(audit.payload("tipo.woff2", b"no aprobado")))

    def test_datos_sinteticos(self):
        inputs = {
            "material-privado": "-----BEGIN " + "PRIVATE KEY-----",
            "perfil": "D:\\" + "Users\\persona-ficticia\\archivo",
            "url": "http:" + "//demo:clave@localhost/",
            "literal": "password" + "=" + repr("sintetico"),
            "variable": "SIM_" + "TOKEN=" + "sintetico",
            "cabecera": "Cookie: prueba=" + "a" * 16,
            "red-interna": "192." + "168.1.2",
            "equipo": "DESKTOP-" + "X" * 8,
            "correo": "una-prueba@" + "ejemplo.educativo",
            "credencial": "ghp_" + "X" * 30,
        }
        for key, data in inputs.items():
            with self.subTest(clase=key):
                self.assertIn((key, 2), list(audit.findings("x.md", "ejercicio\n" + data)))
        self.assertEqual([], list(audit.findings("x.md", "equipo@example.invalid")))

    def test_metadatos(self):
        end = (b"IEND", b"")
        clean = png((b"IHDR", b"\0" * 13), (b"IDAT", b"x"), end)
        self.assertTrue(audit.png(clean))
        for data in (
            clean + b"x",
            clean[:-1],
            clean[:-1] + b"x",
            png((b"tEXt", b"texto"), end),
            png((b"eXIf", b"X"), end),
            png((b"caBX", b"X"), end),
        ):
            self.assertFalse(audit.png(data))

    def test_inventario_legible_sin_git(self):
        path = ROOT / audit.SBOM
        if not path.is_file():
            self.skipTest("El paquete de instalación omite la documentación de publicación")
        obj = json.loads(path.read_bytes())
        files = {item["properties"][0]["value"] for item in obj["components"]}
        files.update({"docs/etapa8/componentes.cdx.json", "package.json"})
        if not all((ROOT / k).is_file() for k in files):
            self.skipTest("La distribución parcial omite componentes opcionales")
        raw = {k: (ROOT / k).read_bytes() for k in files}
        self.assertEqual(obj, audit.inventory(raw))
        setup = "scripts/preparar.ps1"
        altered = raw[setup].replace(b"nodejs.org/", b"example.invalid/")
        with self.assertRaises(ValueError):
            audit.inventory({**raw, setup: altered})
        raw["requirements.txt"] += b"paquete-no-fijado\n"
        with self.assertRaises(ValueError):
            audit.inventory(raw)


@unittest.skipUnless(shutil.which("git"), "La comprobación de referencias requiere Git")
class Historial(unittest.TestCase):
    def setUp(self):
        work = ROOT / ".local" / "tmp"
        work.mkdir(parents=True, exist_ok=True)
        tmp = TemporaryDirectory(dir=work)
        self.addCleanup(tmp.cleanup)
        self.dir = Path(tmp.name)
        self.env = {k: v for k, v in os.environ.items() if not k.startswith("GIT_")}
        self.env.update(
            GIT_CONFIG_NOSYSTEM="1",
            GIT_CONFIG_GLOBAL=os.devnull,
            GIT_AUTHOR_NAME="Proyecto",
            GIT_COMMITTER_NAME="Proyecto",
            GIT_AUTHOR_EMAIL="prueba@example.invalid",
            GIT_COMMITTER_EMAIL="prueba@example.invalid",
        )
        self.run_git("init", "-q")
        self.path = self.dir / "documento.txt"

    def run_git(self, *args):
        return subprocess.check_output(
            ["git", "-c", "core.autocrlf=false", *args],
            cwd=self.dir,
            env=self.env,
            stderr=subprocess.DEVNULL,
        )

    def review(self, *args):
        proc = subprocess.run(
            [
                sys.executable,
                "-I",
                "-B",
                "-S",
                str(ROOT / "scripts/auditar_publicacion.py"),
                "--raiz",
                str(self.dir),
                *args,
            ],
            env=self.env,
            capture_output=True,
        )
        self.assertEqual(b"", proc.stderr)
        self.assertNotIn(b"documento.txt", proc.stdout)
        self.assertNotIn(b"sintetico", proc.stdout)
        return proc.returncode, json.loads(proc.stdout)

    def test_indice_arbol_historia(self):
        self.assertEqual(2, self.review("--historia")[0])
        synthetic = "token" + "=" + repr("sintetico")
        self.path.write_text(synthetic, encoding="utf8")
        self.run_git("add", "--", self.path.name)
        self.path.write_text("ensayo", encoding="utf8")
        code, data = self.review()
        self.assertEqual(1, code)
        self.assertEqual({"literal": 1}, data["clases"])
        self.assertEqual("indice", data["detalle"][0][0])
        self.run_git("commit", "-q", "-m", "primero")
        self.run_git("commit", "-q", "-m", "segundo", "--only", "--", self.path.name)
        (self.dir / "no-versionado.txt").write_text(synthetic, encoding="utf8")
        self.assertEqual(0, self.review()[0])
        self.path.write_text(synthetic, encoding="utf8")
        self.assertEqual(1, self.review()[0])
        self.assertEqual(0, self.review("--indice")[0])
        code, data = self.review("--historia", "--indice")
        self.assertEqual(1, code)
        self.assertEqual(2, data["cobertura"]["commit"])
        self.assertEqual("historia", data["detalle"][0][0])

    def test_arbol_sin_commit(self):
        self.path.write_bytes(b"prueba")
        self.run_git("add", "--", self.path.name)
        self.run_git("commit", "-q", "-m", "primero", "--only", "--", self.path.name)
        self.path.write_bytes(b"%PDF-")
        self.run_git("add", "--", self.path.name)
        tree = self.run_git("write-tree").decode().strip()
        self.run_git("update-ref", "refs/prueba/datos", tree)
        self.path.write_bytes(b"prueba")
        self.run_git("add", "--", self.path.name)
        code, data = self.review("--historia")
        self.assertEqual(1, code)
        self.assertEqual(1, data["cobertura"]["arboles_adicionales"])
        self.assertIn("objeto-fuera-de-commit", data["clases"])
        self.assertIn("formato-privado", data["clases"])
