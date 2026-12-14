"""Caché sólo de código y ciclo de vida de los procesos en reserva."""

import unittest
from contextlib import closing
from pathlib import Path
from unittest.mock import patch

from integraciones.yamcs.avanzado import instancia
from socl.avanzado.archivo import ROOT, Invalid
from socl.avanzado.control import Control
from socl.avanzado.segmento import standby
from tests.temporales import TemporaryDirectory


class Preparation(unittest.TestCase):
    def setUp(self):
        self.home = Path(self.enterContext(TemporaryDirectory(dir=ROOT / ".local/tmp")))

    def test_cancelar_o_fallar_no_deja_libro_ni_hijos(self):
        with self.assertRaises(TimeoutError), standby() as pair:
            self.assertTrue(all(w.child.is_alive() and w.step == 0 for w in pair))
            self.assertNotEqual(pair[0].key, pair[1].key)
            raise TimeoutError
        self.assertTrue(all(w.child is None for w in pair))
        self.assertFalse(list(self.home.iterdir()))

    def test_primera_trama_usa_procesos_reservados_una_sola_vez(self):
        with standby() as pair:
            pids = [w.child.pid for w in pair]
            with closing(
                Control(self.home / "libro", reserved_run="123456789abc", workers=pair)
            ) as ctrl:
                self.assertEqual([w.child.pid for w in pair], pids)
                self.assertTrue(all(w.step > 0 for w in pair))
                self.assertEqual(ctrl.store.total, 1)
                self.assertEqual(ctrl.store.run, "123456789abc")
                ctrl.store.verify()
                with self.assertRaises(Invalid):
                    Control(self.home / "otro", reserved_run="111111111111", workers=pair)
                self.assertFalse((self.home / "otro").exists())
        self.assertTrue(all(w.child is None for w in pair))

    def test_reserva_sin_turno_o_en_orden_incorrecto(self):
        with standby() as pair:
            with self.assertRaises(Invalid):
                Control(self.home / "a", workers=pair)
            with self.assertRaises(Invalid):
                Control(self.home / "b", reserved_run="0123456789ab", workers=pair[::-1])
        self.assertFalse(list(self.home.iterdir()))


class Build(unittest.TestCase):
    def setUp(self):
        self.home = Path(self.enterContext(TemporaryDirectory(dir=ROOT / ".local/tmp")))
        self.enterContext(patch.object(instancia, "BASE", self.home))
        self.item = self.home / "Canal.class"
        self.item.write_bytes(b"datos de ensayo")
        self.enterContext(patch.object(instancia, "BUILD_OUTPUT", instancia._digest([self.item])))

    def reusable(self, fingerprint=instancia.BUILD_INPUT):
        return instancia._reusable(self.home, {self.item.name}, fingerprint)

    def test_cambio_de_fuente_de_opciones_o_de_bytes_invalida(self):
        self.assertTrue(self.reusable())
        self.assertFalse(self.reusable("otra compilación"))
        self.assertNotEqual(
            instancia._digest([self.item], "-17"), instancia._digest([self.item], "-21")
        )
        self.item.write_bytes(b"datos distintos")
        self.assertFalse(self.reusable())
        self.item.unlink()
        self.assertFalse(self.reusable())

    def test_identificador_local_y_distinto_por_proceso(self):
        first = instancia._channel_id()
        self.assertRegex(first, r"^-Dio\.netty\.machineId=02(?::[0-9a-f]{2}){7}$")
        self.assertNotEqual(first, instancia._channel_id())

    def test_falla_con_salidas_no_declaradas(self):
        (self.home / "otra.class").write_bytes(b"otro")
        with self.assertRaises(ValueError):
            self.reusable()
