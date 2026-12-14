"""Cortes realmente cifrados en la unidad del proyecto con un registro sintético, sin servicios ni WSL."""

import io
import json
import os
import secrets
import sqlite3
import unittest
from contextlib import closing, redirect_stdout
from pathlib import Path
from unittest.mock import patch

from integraciones.continuidad import custodia, paquete
from integraciones.continuidad.__main__ import main as continuidad
from socl.avanzado import respaldo
from socl.avanzado.acceso import Access, subject
from socl.avanzado.archivo import ROOT, Corrupt, Ledger
from socl.ubicacion import en_unidad_local
from tests.temporales import TemporaryDirectory


class RespaldoTurno(unittest.TestCase):
    def setUp(self):
        tmp = ROOT / ".local/tmp"
        self.assertTrue(en_unidad_local(tmp))
        tmp.mkdir(exist_ok=True, parents=True)
        self.root = Path(self.enterContext(TemporaryDirectory(dir=tmp)))
        self.src = self.root / "etapa6"
        self.enterContext(patch.object(respaldo, "BASE", self.src))
        self.enterContext(patch.object(paquete, "BASE", self.root / "etapa5"))
        self.folder = self.src / "operacion"
        self.db = self.folder / "turno.sqlite"
        self.dest = paquete.named("copias", "turno-demo")
        self.output = paquete.named("restauraciones", "aula")
        self.data = {"run": secrets.token_hex(6), "t": 5, "speed": 0}
        self.ledger = self.enterContext(closing(Ledger(self.folder)))
        self.ledger.commit(self.data, "aula", "inicio", [], [{"seq": 1}])

    def test_corte_abierto_verificar_y_restaurar_con_cli(self):
        # La clave de cliente y la asignación de este usuario son sintéticas.
        acl = Access(self.src)
        fake = secrets.token_urlsafe(32)
        (self.src / "cliente.dpapi").write_bytes(
            custodia.protect(fake.encode(), b"socl.turno.oidc.v1")
        )
        acl.assign("prueba", ["station"])
        user = subject("prueba") + ".dpapi"
        for name in (
            "tierra/resultado.json",
            "validacion/turno.sqlite",
            "operacion/lock",
            "otra.dpapi",
        ):
            path = self.src / name
            path.parent.mkdir(exist_ok=True)
            path.write_bytes(b"excluido")
        initial = self.db.read_bytes()
        with closing(sqlite3.connect(self.db)) as writer:
            writer.execute("BEGIN IMMEDIATE")
            writer.execute("UPDATE checkpoint SET state=zeroblob(20)")
            info = json.loads(respaldo.backup("demo"))
            writer.rollback()
        self.assertEqual(self.db.read_bytes(), initial)
        self.ledger.verify()
        self.assertEqual(info["copia"], "turno-demo")
        self.assertEqual((info["revision"], info["total"], info["files"]), (1, 1, 5))
        self.assertNotIn(self.ledger.key, (self.dest / "centro.aes").read_bytes())
        self.assertNotIn(fake, json.dumps(info))
        self.assertEqual({p.name for p in self.dest.iterdir()}, {"centro.aes", "clave.dpapi"})
        self.ledger.commit({**self.data, "t": 10}, "aula", "paso", [], [{"seq": 2}])
        stdout = io.StringIO()
        with redirect_stdout(stdout):
            continuidad(["verificar", info["copia"]])
            continuidad(["restaurar", info["copia"], "aula"])
        self.assertIn(info["cut_utc"], stdout.getvalue())
        restored = self.output / "etapa6"
        self.assertEqual(
            {p.relative_to(restored).as_posix() for p in restored.rglob("*") if p.is_file()},
            {
                "operacion/turno.sqlite",
                "operacion/turno.key",
                "cliente.dpapi",
                user,
                "accesos.jsonl",
            },
        )
        self.assertEqual(
            (restored / "accesos.jsonl").read_bytes(), (self.src / "accesos.jsonl").read_bytes()
        )
        copy = Access(restored)
        self.assertEqual(copy.key(), fake)
        self.assertEqual(copy.resolve("prueba", "operador")[1], ["station"])
        with closing(Ledger(restored / "operacion")) as db:
            self.assertEqual(db.state, self.data)
            self.assertEqual(db.revision, 1)
            self.assertEqual(db.total, 1)
        self.assertEqual(self.ledger.revision, 2)
        with self.assertRaises(FileExistsError):
            respaldo.backup("demo")
        self.assertFalse(list(paquete.BASE.glob("trabajo-*")))

    def test_sin_accesos_y_rechazo_de_nombre(self):
        for name in ("", "_a", "../demo", "a:b", "x" * 35, None):
            with self.assertRaises(ValueError):
                respaldo.backup(name)
        result = json.loads(respaldo.backup("demo"))
        self.assertEqual(result["files"], 2)
        manifest = paquete.open_backup(self.dest)
        self.assertEqual(manifest["metadata"]["kind"], "turno")
        self.assertEqual(manifest["metadata"]["run"], self.data["run"])

    def test_no_crear_origen_ausente(self):
        missing = self.root / "ausente"
        with patch.object(respaldo, "BASE", missing):
            with self.assertRaises(Corrupt):
                respaldo.backup("demo")
        self.assertFalse(missing.exists())
        self.assertFalse(self.dest.exists())

    def test_rechazar_cadena_invalida_sin_publicar(self):
        with self.ledger.db:
            self.ledger.db.execute("UPDATE ledger SET mac=zeroblob(32)")
        with self.assertRaises(Corrupt):
            respaldo.backup("demo")
        self.assertFalse(self.dest.exists())
        self.assertFalse(list(paquete.BASE.glob("trabajo-*")))

    def test_rechazar_enlace_y_registro_parcial(self):
        path = self.src / "accesos.jsonl"
        path.write_bytes(b'{"parcial":')
        with self.assertRaises(Corrupt):
            respaldo.backup("demo")
        path.write_bytes(b'{"evento":"completo"}\n')
        os.link(path, self.src / "alias")
        with self.assertRaises(Corrupt):
            respaldo.backup("demo")
        self.assertFalse(self.dest.exists())

    def test_cambio_de_permisos_durante_el_corte(self):
        snapshot = respaldo._snapshot

        def concurrent(origin, target):
            info = snapshot(origin, target)
            (self.src / (subject("nuevo") + ".dpapi")).write_bytes(secrets.token_bytes(32))
            return info

        with patch.object(respaldo, "_snapshot", side_effect=concurrent):
            with self.assertRaisesRegex(Corrupt, "Cambió"):
                respaldo.backup("demo")
        self.assertFalse(self.dest.exists())
        self.assertFalse(list(paquete.BASE.glob("trabajo-*")))
