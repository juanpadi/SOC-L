"""Pruebas en la unidad del proyecto con copias y credenciales sintéticas. No requieren WSL ni servicios."""

import json
import os
import secrets
import unittest
from pathlib import Path
from unittest.mock import patch
from zipfile import ZipFile

from integraciones.continuidad import captura, custodia, inventario, paquete
from socl.ubicacion import en_unidad_local
from tests.temporales import TemporaryDirectory


class Continuidad(unittest.TestCase):
    def setUp(self):
        parent = custodia.ROOT / ".local" / "tmp"
        self.assertTrue(en_unidad_local(parent))
        parent.mkdir(exist_ok=True, parents=True)
        self.base = Path(self.enterContext(TemporaryDirectory(dir=parent)))
        self.enterContext(patch.object(paquete, "BASE", self.base))
        self.src = self.base / "fuente"
        self.src.mkdir()
        self.folder = paquete.named("copias", "prueba")
        self.output = paquete.named("restauraciones", "aula-01")
        self.fixture = secrets.token_bytes(64)
        (self.src / "ejemplo").write_bytes(self.fixture)

    def test_custodia_por_perfil_y_proposito(self):
        path = self.base / "custodia"
        self.enterContext(patch.object(custodia, "BASE", path))
        self.enterContext(patch.object(custodia, "RESCUE", path / "prueba.dpapi"))
        password = secrets.token_hex(24)
        custodia.save_rescue("aula-local", password)
        blob = custodia.RESCUE.read_bytes()
        self.assertNotIn(password.encode(), blob)
        self.assertEqual(custodia.read_rescue(), ["aula-local", password])
        with self.assertRaises(OSError):
            custodia.recover(blob, paquete.WRAP)
        with self.assertRaises(FileExistsError):
            custodia.save_rescue("aula-local", password)
        with patch.object(custodia.sys.stdout, "isatty", return_value=False):
            with self.assertRaises(ValueError):
                custodia.interactive("ver")

    def test_ida_y_vuelta_sin_reemplazo(self):
        marker = {"prueba": "ñandú"}
        paquete.create(self.src, self.folder, marker)
        self.assertNotIn(self.fixture, (self.folder / "centro.aes").read_bytes())
        self.assertEqual(paquete.open_backup(self.folder)["metadata"], marker)
        paquete.open_backup(self.folder, self.output)
        self.assertEqual((self.output / "ejemplo").read_bytes(), self.fixture)
        with self.assertRaises(FileExistsError):
            paquete.open_backup(self.folder, self.output)
        with self.assertRaises(FileExistsError):
            paquete.create(self.src, self.folder, {})
        self.assertFalse(list(self.base.glob("trabajo-*")))

    def test_portable_sin_dpapi(self):
        paquete.create(self.src, self.folder, {})
        phrase = secrets.token_urlsafe(24)
        with self.assertRaises(ValueError):
            paquete.portable(self.folder, "corta")
        paquete.portable(self.folder, phrase)
        (self.folder / "clave.dpapi").unlink()
        with self.assertRaises(ValueError):
            paquete.open_backup(self.folder, self.output, phrase + "x")
        self.assertFalse(self.output.exists())
        paquete.open_backup(self.folder, self.output, phrase)
        self.assertEqual((self.output / "ejemplo").read_bytes(), self.fixture)

    def test_no_publica_contenido_sin_autenticar(self):
        paquete.create(self.src, self.folder, {})
        path = self.folder / "centro.aes"
        raw = path.read_bytes()
        for i in (0, len(raw) // 2, len(raw) - 1):
            path.write_bytes(raw[:i] + bytes([raw[i] ^ 1]) + raw[i + 1 :])
            with self.assertRaises(ValueError):
                paquete.open_backup(self.folder, self.output)
            self.assertFalse(self.output.exists())
            self.assertFalse(list(self.base.glob("trabajo-*")))

    def test_manifiesto_y_nombres(self):
        for name in ("../prueba", "com1", "a\\b", "alias:otra", "x//y", "/fuera", "a."):
            with self.assertRaises(ValueError):
                paquete._check_name(name)
            with self.assertRaises(ValueError):
                paquete.named("copias", name)
        archive = self.base / "prueba.zip"
        for name in ("../escapa", "muestra"):
            with ZipFile(archive, "w") as z:
                z.writestr(name, b"a")
                z.writestr(
                    "indice.json",
                    json.dumps(
                        {
                            "schema": "socl.continuidad.v1",
                            "files": {name: {"bytes": 1, "sha256": "0" * 64}},
                        }
                    ),
                )
            with self.assertRaises(ValueError):
                paquete._readback(archive)
        self.assertFalse((self.base / "escapa").exists())

    def test_rechaza_enlaces_duros_y_fuera_de_g(self):
        os.link(self.src / "ejemplo", self.src / "alias")
        with self.assertRaises(ValueError):
            paquete.create(self.src, self.folder, {})
        self.assertFalse(self.folder.exists())
        with self.assertRaises(ValueError):
            custodia.private(Path("C:/destino"))

    def test_fallo_de_corte_reanuda_sin_publicar(self):
        self.enterContext(patch.object(captura, "_preflight"))
        self.enterContext(patch.object(captura, "_windows", return_value={}))
        self.enterContext(patch.object(paquete, "create"))
        start = self.enterContext(patch.object(captura.centro, "start"))
        stop = self.enterContext(patch.object(captura, "_stop", side_effect=RuntimeError("corte")))
        with self.assertRaisesRegex(RuntimeError, "corte"):
            captura.backup("prueba")
        stop.assert_called_once()
        start.assert_called_once_with("todo")
        start.side_effect = SystemExit("inicio")
        with self.assertRaisesRegex(RuntimeError, "Fallaron el corte y la reanudación"):
            captura.backup("prueba")
        self.assertFalse(self.folder.exists())

    def test_sin_copia_preventiva_no_detiene(self):
        self.enterContext(patch.object(captura, "_preflight"))
        self.enterContext(patch.object(captura, "_windows", return_value={}))
        stop = self.enterContext(patch.object(captura, "_stop"))
        with self.assertRaisesRegex(ValueError, "vacías"):
            captura.backup("prueba")
        stop.assert_not_called()

    def test_reconoce_escucha_local_y_inesperada(self):
        data = "\n".join(
            f"LISTEN 0 10 {bind}:9200 *:*"
            for bind in ("[::ffff:127.0.0.1]", "[::1]", "0.0.0.0", "[::]", "*")
        )
        findings = inventario.bindings(data, {9200})
        self.assertEqual(sum(i["bind"] == "FUERA_DE_LOOPBACK" for i in findings), 3)
        self.assertEqual(inventario.bindings(data, {9300}), [])
