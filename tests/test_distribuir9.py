"""Correspondencia exacta entre objetos de una revisión y el ZIP, sin instalar ni usar Git real."""

import hashlib
import unittest
from io import BytesIO
from unittest.mock import Mock, patch
from zipfile import ZipFile, ZipInfo

from scripts import distribuir as dist

REV = "a" * 40
PREFIX = "SOC-L-fuentes-" + REV[:12] + "/"


class Distribucion(unittest.TestCase):
    def setUp(self):
        self.source = {
            "SOC-L.cmd": b"@echo off\nexit /b 0\n",
            "scripts/prueba.py": b"valor = 7\n",
            "docs/prueba.png": (dist.ROOT / "socl/ui/brand/austral-32.png").read_bytes(),
        }
        self.archive = {**self.source, "SOC-L.cmd": b"@echo off\r\nexit /b 0\r\n"}
        self.enterContext(patch.object(dist, "TOP", {"SOC-L.cmd"}))
        self.enterContext(patch.object(dist, "git", side_effect=self.git))

    def git(self, *args, data=None):
        ids = [f"{i:040x}".encode() for i in range(len(self.source))]
        if args == ("cat-file", "-t", REV):
            return b"commit\n"
        if args == ("ls-tree", "-rz", REV):
            return b"".join(
                b"100644 blob " + oid + b"\t" + name.encode() + b"\0"
                for name, oid in zip(self.source, ids, strict=True)
            )
        self.assertEqual(args, ("cat-file", "--batch"))
        self.assertEqual(data, b"\n".join(ids) + b"\n")
        return b"".join(
            oid + b" blob " + str(len(blob)).encode() + b"\n" + blob + b"\n"
            for oid, blob in zip(ids, self.source.values(), strict=True)
        )

    def package(self, *, comment=REV, extra=None, link=False):
        buffer = BytesIO()
        with ZipFile(buffer, "w") as z:
            z.comment = comment.encode()
            for name in ("", "scripts/", "docs/"):
                z.writestr(PREFIX + name, b"")
            for name, body in self.archive.items():
                meta = ZipInfo(PREFIX + name)
                if link and name == "scripts/prueba.py":
                    meta.create_system = 3
                    meta.external_attr = 0o120777 << 16
                z.writestr(meta, body)
            if extra:
                z.writestr(PREFIX + extra, b"")
        file = Mock()
        file.open.return_value = BytesIO(buffer.getvalue())
        return file, hashlib.sha256(buffer.getvalue()).hexdigest()

    def test_un_solo_commit_y_crlf_exclusivo_de_cmd(self):
        file, sha = self.package()
        files = dist.sources(REV)
        self.assertEqual(list(files), list(self.source))
        self.assertEqual(dist.audit(file, PREFIX, files), sha)
        file.open.assert_called_once_with("rb")

    def test_rechaza_ejecutable_disfrazado_y_secreto_aun_si_coinciden_con_git(self):
        for data in (b"MZpayload", b"secret" + b" = 'valor-sintetico'"):
            with self.subTest(tipo=data[:2]):
                self.source["scripts/prueba.py"] = self.archive["scripts/prueba.py"] = data
                file, _ = self.package()
                with self.assertRaisesRegex(ValueError, "no distribuible"):
                    dist.audit(file, PREFIX, dist.sources(REV))

    def test_rechaza_datos_agregados_al_zip(self):
        file, _ = self.package()
        stream = file.open.return_value
        file.open.return_value = BytesIO(stream.getvalue() + b"anexo")
        with self.assertRaises(ValueError):
            dist.audit(file, PREFIX, dist.sources(REV))

    def test_rechaza_contenido_distinto_aun_con_crc_y_huella_nuevos(self):
        files = dist.sources(REV)
        for name, changed in (
            ("scripts/prueba.py", b"valor = 8\n"),
            ("scripts/prueba.py", b"valor = 7\r\n"),
            ("SOC-L.cmd", self.source["SOC-L.cmd"]),
            ("SOC-L.cmd", b"@echo off\r\nexit /b 0\n"),
            ("docs/prueba.png", b"\x89PNG\r\n\x1a\n\x01"),
        ):
            with self.subTest(name=name), patch.dict(self.archive, {name: changed}):
                file, _ = self.package()
                with self.assertRaisesRegex(ValueError, "contenido difiere"):
                    dist.audit(file, PREFIX, files)

    def test_rechaza_revision_ambigua_u_otro_comentario_con_mismo_prefijo(self):
        for rev in ("HEAD", REV[:12], REV + "\n"):
            with self.assertRaises(ValueError):
                dist.sources(rev)
        file, _ = self.package(comment=REV[:-1] + "b")
        with self.assertRaisesRegex(ValueError, "otra revisión"):
            dist.audit(file, PREFIX, dist.sources(REV))

    def test_rechaza_objeto_de_otro_tipo_o_respuesta_incompleta(self):
        files = dist.sources(REV)
        for data in (
            b"",
            b"otro blob 1\nx\n",
            files.blobs[0] + b" tree 1\nx\n",
            files.blobs[0] + b" blob 9\nx",
        ):
            file, _ = self.package()
            with (
                patch.object(dist, "git", return_value=data),
                self.assertRaisesRegex(ValueError, "blob"),
            ):
                dist.audit(file, PREFIX, files)

    def test_inventario_no_autoriza_directorios_extra_enlaces_ni_bases(self):
        files = dist.sources(REV)
        for options in (dict(extra="pruebas/"), dict(extra="docs/otro.md"), dict(link=True)):
            file, _ = self.package(**options)
            with self.assertRaises(ValueError):
                dist.audit(file, PREFIX, files)
        self.archive["docs/prueba.png"] = self.source["docs/prueba.png"] = b"SQLite format 3\x00"
        file, _ = self.package()
        with self.assertRaisesRegex(ValueError, "no distribuible"):
            dist.audit(file, PREFIX, dist.sources(REV))
