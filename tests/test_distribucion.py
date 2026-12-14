"""El paquete publicable no recorre la copia de trabajo."""

import unittest
from pathlib import Path
from zipfile import ZipFile

from scripts.distribuir import PRIVATE, ROOT, allowed, audit
from tests.temporales import TemporaryDirectory


class DistributionTests(unittest.TestCase):
    def test_allowlist_excludes_local_files(self):
        for name in (
            ".local/mission/mission.sqlite",
            "tests/clave.key",
            "scripts/turno.key",
            "docs/sessions/datos.md",
            "docs/copias/tabla.md",
            "scripts/perfil_privado/config.py",
            "scripts/sesiones/app.js",
            "tests/modelo.sqlite",
            "socl/caches/lote.js",
            "scripts/.env",
            "socl/ui/node_modules/dependency.js",
            "integraciones/yamcs/lib/a.jar",
            ".venv/Lib/site-packages/module.py",
            "tests/operador.json",
            "docs/ejecucion.txt",
            "docs/etapa3/packet-viewer.png",
            "scripts/tutorial10/rodar.py",
            "docs/../datos.md",
            "socl/credentials/account.py",
            "integraciones/yamcs/telemetria.bin",
            "socl\\secrets\\pass.py",
            "scripts/usuario.pem",
            "scripts/otro.ps1",
            "tests/turno.jsonl",
            "socl/ui/desconocido.ico",
            "integraciones/identidad/privado.properties",
            "docs/.local/foo.md",
        ):
            self.assertFalse(allowed(name), name)
        self.assertTrue(allowed("Preparar.cmd"))
        self.assertTrue(allowed("scripts/preparar.ps1"))
        self.assertTrue(allowed("integraciones/yamcs/socl.xml"))
        self.assertTrue(allowed("socl/ui/plex-sans.woff2"))
        self.assertTrue(allowed("socl/ui/brand/austral.ico"))
        self.assertTrue(allowed("integraciones/identidad/login/theme.properties"))
        self.assertIsNotNone(PRIVATE.search(b"-----BEGIN " + b"OPENSSH PRIVATE KEY-----"))

    def test_extra_entries_or_database_bytes_rejected(self):
        with TemporaryDirectory(dir=ROOT / ".local" / "tmp") as folder:
            path = Path(folder) / "fuente.zip"
            for name, body in (
                ("demo/scripts/task.py", b"SQLite format 3\x00"),
                ("demo/.env", b"p"),
                ("demo/scripts/other.py", b"pass"),
            ):
                with ZipFile(path, "w") as f:
                    f.writestr(name, body)
                with self.assertRaises(ValueError):
                    audit(path, "demo/", ["scripts/task.py"])
