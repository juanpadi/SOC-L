"""Ensayos privados de continuidad. Sin JVM, sesiones de identidad ni puertos reales."""

import hmac
import json
import os
import secrets
import sqlite3
import unittest
from contextlib import closing
from pathlib import Path
from unittest.mock import patch

from integraciones.continuidad import paquete
from integraciones.continuidad.custodia import protect
from integraciones.yamcs.avanzado import Centro
from integraciones.yamcs.avanzado.instancia import PURPOSE
from socl.__main__ import exclusive
from socl.avanzado.archivo import ROOT, Corrupt, Ledger, canon
from socl.centro import respaldo
from socl.ubicacion import en_unidad_local
from tests.temporales import TemporaryDirectory


class RespaldoCentro(unittest.TestCase):
    def setUp(self):
        tmp = ROOT / ".local/tmp"
        self.assertTrue(en_unidad_local(tmp))
        tmp.mkdir(exist_ok=True, parents=True)
        self.base = Path(self.enterContext(TemporaryDirectory(dir=tmp)))
        self.folder = self.base / "etapa6/operacion"
        self.yamcs = self.base / "etapa7/yamcs"
        self.enterContext(patch.object(respaldo.turno, "BASE", self.folder.parent))
        self.enterContext(patch.object(respaldo, "YAMCS", self.yamcs))
        self.enterContext(patch.object(paquete, "BASE", self.base / "etapa5"))
        sockets = self.enterContext(patch.object(respaldo, "socket"))
        self.bind = sockets.socket.return_value.__enter__.return_value.bind
        self.run = secrets.token_hex(6)
        self.target = paquete.named("copias", "centro7-aula")
        self.channel = secrets.token_bytes(32)
        self.current = self.yamcs / "data" / self.run
        self.cursor = self.current / "canal/avance.json"
        self.cursor.parent.mkdir(parents=True)
        self.secret = secrets.token_urlsafe(28)
        self.seal("cliente.dpapi", dict(client="yamcs-turno", key=self.secret, validation=False))
        self.seal(
            f"secreto-{self.run}.dpapi",
            dict(channel=self.channel.hex(), monitor=self.secret, server=self.secret),
        )
        self.rows = [
            dict(seq=3, utc=10000, received=10250, wall=19000),
            dict(seq=3, utc=10000, received=10251, wall=19000),
            dict(seq=2, utc=5000, received=20250, wall=22000),
        ]
        with closing(Ledger(self.folder)) as d:
            d.commit(dict(run=self.run, t=20, speed=0), "aula", "inicio", [], self.rows)
        self.advance(3)

    def seal(self, name, data):
        (self.yamcs / name).write_bytes(protect(canon(data), PURPOSE + name.encode()))

    def advance(self, n, **fields):
        obj = Centro()
        obj.run = self.run
        obj._channel = self.channel
        data = dict(packets=n, **(self.rows[n - 1] if n else dict.fromkeys(self.rows[0])))
        data.update(fields)
        self.cursor.write_bytes(obj._pack("avance.json", canon(data)))

    def test_cifrado_restauracion_y_orden_de_entrega(self):
        old = secrets.token_hex(6)
        older = self.yamcs / "data" / old / "canal"
        older.mkdir(parents=True)
        (older / "historico").write_bytes(b"anterior")
        self.seal(f"secreto-{old}.dpapi", dict(channel=secrets.token_hex(32)))
        (self.current / "00007.sst").write_bytes(secrets.token_bytes(128))
        (self.yamcs / "data" / "catalogo").write_bytes(b"prueba")
        for name in [
            "tmp/salida",
            "etc/config",
            "copia.dpapi",
            "../yamcs-ensayo/data/otro",
            "secreto-prueba.dpapi",
        ]:
            path = self.yamcs / name
            path.parent.mkdir(exist_ok=True, parents=True)
            path.write_bytes(b"excluido")
        result = respaldo.backup("aula")
        self.bind.assert_called_once_with(("127.0.0.8", 18090))
        self.assertEqual((result["packets"], result["backlog"], result["ciclos"]), (3, 0, 2))
        self.assertEqual({p.name for p in self.target.iterdir()}, {"centro.aes", "clave.dpapi"})
        self.assertNotIn(self.secret, json.dumps(result))
        self.assertNotIn(self.secret.encode(), (self.target / "centro.aes").read_bytes())
        with self.assertRaises(FileExistsError):
            respaldo.backup("aula")
        # El ensayo debe funcionar aunque la fuente ya haya cambiado.
        self.cursor.write_bytes(b"modificado")
        self.bind.reset_mock()
        with patch.object(respaldo, "YAMCS", self.base / "no-existe"):
            restored = respaldo.ensayo("aula")
        self.bind.assert_not_called()
        self.assertEqual(restored, {k: v for k, v in result.items() if k != "bytes"})
        self.assertEqual(self.cursor.read_bytes(), b"modificado")
        self.assertFalse(list(paquete.BASE.glob("trabajo-*")))
        paths = paquete.open_backup(self.target)["files"]
        self.assertEqual(
            set(paths),
            {
                "etapa6/operacion/turno.key",
                "etapa6/operacion/turno.sqlite",
                "etapa7/yamcs/cliente.dpapi",
                "etapa7/yamcs/data/catalogo",
                f"etapa7/yamcs/secreto-{self.run}.dpapi",
                f"etapa7/yamcs/secreto-{old}.dpapi",
                f"etapa7/yamcs/data/{old}/canal/historico",
                f"etapa7/yamcs/data/{self.run}/00007.sst",
                f"etapa7/yamcs/data/{self.run}/canal/avance.json",
            },
        )

    def test_cola_y_publicacion_inicial(self):
        for pos in (0, 2):
            self.advance(pos)
            name = f"p-{pos}"
            self.assertEqual(respaldo.backup(name)["backlog"], 3 - pos)
            self.assertEqual(respaldo.ensayo(name)["packets"], pos)

    def test_exclusion_de_procesos(self):
        with exclusive(self.folder):
            with self.assertRaisesRegex(RuntimeError, "Cerrá"):
                respaldo.backup("aula")
        self.bind.side_effect = OSError()
        with self.assertRaisesRegex(RuntimeError, "Yamcs"):
            respaldo.backup("aula")
        self.assertFalse(self.target.exists())

    def test_cursor_inconsistente(self):
        # Mismo nombre y clave, pero otro ciclo. La etiqueta HMAC debe fallar.
        frame = self.cursor.read_bytes()[32:]
        self.cursor.write_bytes(
            hmac.digest(self.channel, b"otro/avance.json\n" + frame, "sha256") + frame
        )
        with self.assertRaisesRegex(Corrupt, "HMAC"):
            respaldo.backup("aula")
        self.advance(2, received=10250)
        with self.assertRaisesRegex(Corrupt, "acuse"):
            respaldo.backup("aula")
        self.advance(3, packets=4)
        with self.assertRaisesRegex(Corrupt, "incompatible"):
            respaldo.backup("aula")
        self.assertFalse(self.target.exists())

    def test_cambios_o_enlaces(self):
        save = respaldo.turno._copy

        def mutate(dest):
            result = save(dest)
            (self.current / "nuevo").write_bytes(b"otro")
            return result

        with patch.object(respaldo.turno, "_copy", side_effect=mutate):
            with self.assertRaisesRegex(Corrupt, "cambiaron"):
                respaldo.backup("aula")
        os.link(self.cursor, self.base / "ajeno")
        with self.assertRaises(Corrupt):
            respaldo.backup("aula")
        self.assertFalse(self.target.exists())

    def test_datos_de_otro_ambito(self):
        for bad in ("", None, "a:b", "../ruta", "a" * 33):
            for fn in (respaldo.backup, respaldo.ensayo):
                with self.assertRaises(ValueError):
                    fn(bad)
        self.seal("cliente.dpapi", dict(client="yamcs-ensayo", key=self.secret, validation=True))
        with self.assertRaisesRegex(Corrupt, "ámbito"):
            respaldo.backup("aula")
        self.assertFalse(self.target.exists())

    def test_indice_alterado_y_lectura_integra_en_ensayo(self):
        respaldo.backup("aula")
        with paquete.temp() as work:
            stage = work / "extraido"
            meta = paquete.open_backup(self.target, stage)["metadata"]
            paquete.create(stage, paquete.named("copias", "centro7-marca"), dict(meta, total=0))
            with self.assertRaisesRegex(Corrupt, "índice"):
                respaldo.ensayo("marca")
            cursor = stage / self.cursor.relative_to(self.base)
            cursor.write_bytes(cursor.read_bytes() + b" ")
            paquete.create(stage, paquete.named("copias", "centro7-roto"), meta)
            with self.assertRaisesRegex(Corrupt, "HMAC"):
                respaldo.ensayo("roto")
            cursor.write_bytes(self.cursor.read_bytes())
            with closing(sqlite3.connect(stage / "etapa6/operacion/turno.sqlite")) as db:
                with db:
                    db.execute("UPDATE ledger SET mac=zeroblob(32)")
            paquete.create(stage, paquete.named("copias", "centro7-registro"), meta)
            with self.assertRaisesRegex(Corrupt, "Cadena"):
                respaldo.ensayo("registro")
        self.assertFalse(list(paquete.BASE.glob("trabajo-*")))
