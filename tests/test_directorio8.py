"""Controles estáticos del directorio opcional. No se abre WSL ni se accede a red."""

import hashlib
import json
import unittest
from pathlib import Path
from unittest.mock import Mock, patch

from integraciones import directorio as ad
from integraciones.directorio import dominio
from tests.temporales import TemporaryDirectory


class Directorio(unittest.TestCase):
    def setUp(self):
        self.folder = Path(
            self.enterContext(TemporaryDirectory(dir=ad.ROOT / ".local/tmp"))
        )

    def test_procedencia(self):
        signed = ad.manifest()
        rows = signed["packages"]
        self.assertEqual(signed["signing_key"], "F6ECB3762474EDA9D21B7022871920D1991BC93C")
        self.assertEqual(len(rows), 54)
        self.assertEqual(sum(int(p["Size"]) for p in rows.values()), 68899444)
        self.assertEqual(rows["samba"]["Version"], rows["samba-ad-dc"]["Version"])
        self.assertEqual(len({Path(ad.validate(p)).name for p in rows.values()}), len(rows))

    def test_indice_modificado(self):
        signed = ad.manifest()
        signed["packages"].pop("samba")
        p = self.folder / "indice.json"
        p.write_text(json.dumps(signed), encoding="utf8")
        with patch.object(ad, "INDEX", p), self.assertRaises(ValueError):
            ad.manifest()

    def test_paquete_alterado(self):
        row = ad.manifest()["packages"]["samba"]
        p = self.folder / Path(row["Filename"]).name
        p.write_bytes(b"ensayo")
        with (
            patch.object(ad, "BASE", self.folder),
            patch.object(ad.urllib.request, "build_opener") as download,
        ):
            with self.assertRaises(ValueError):
                ad.package(row, download=True)
            download.assert_not_called()
            self.assertEqual(ad.verify(p, hashlib.sha256(b"ensayo").hexdigest()), p)

    def test_destinos_limitados(self):
        row = ad.manifest()["packages"]["samba"]
        for part in (
            "../archivo.deb",
            "//ejemplo/archivo.deb",
            "pool/main/s/samba/../x_amd64.deb",
            "pool/main/s/samba/a_arm64.deb",
            "pool/main/s/samba/a_amd64.deb?d=1",
        ):
            with self.subTest(part=part), self.assertRaises(ValueError):
                ad.validate(dict(row, Filename=part))
        with self.assertRaises(ValueError):
            ad.safe(ad.ROOT.parent / "fuera")

    def test_parte_requiere_token_y_grupo(self):
        kc = dominio.Federation(Mock())
        kc.ad.child.poll.return_value = None
        for active, group in (
            (True, False),
            (False, True),
            (None, True),
            (False, False),
            (True, True),
        ):
            with (
                patch.object(kc, "active", return_value=dict(activo=active)),
                patch.object(kc, "member", return_value=group),
            ):
                decision = kc.access()
                self.assertIs(decision["lectura"], active is True and group)
                self.assertEqual("parte" in decision, decision["lectura"])
        kc.ad.child = None
        with (
            patch.object(kc, "active", return_value=dict(activo=True)),
            patch.object(kc, "member") as lookup,
        ):
            self.assertFalse(kc.access()["lectura"])
            lookup.assert_not_called()

    def test_auditoria_sin_credenciales(self):
        with (
            patch.object(dominio, "ADMIN_CHANGES", []),
            patch.object(dominio, "run", return_value=""),
        ):
            dominio.samba("user", "create", "nombre-sintetico", "clave-no-registrada")
            self.assertEqual(dominio.ADMIN_CHANGES, ["user create"])
