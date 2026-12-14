"""Ciclo de la reserva, expiración y señal de inicio vinculada al supervisor."""

import secrets
import unittest
from pathlib import Path
from threading import Event
from unittest.mock import Mock, patch

from socl.avanzado.archivo import ROOT, Invalid, wall
from socl.campus import reserva
from socl.campus import sesion as ss
from socl.campus.inicio import Welcome
from tests.temporales import TemporaryDirectory


class Reservation(unittest.TestCase):
    def setUp(self):
        tmp = self.enterContext(TemporaryDirectory(dir=ROOT / ".local/tmp"))
        self.home = Path(tmp)
        self.enterContext(patch.object(ss, "BASE", self.home))
        self.sid = secrets.token_hex(16)
        self.ref = secrets.token_hex(16)
        self.live = dict(
            sid=self.sid, state="preparado", reservation=self.ref, profile="Operations"
        )
        self.update()

    def update(self, **fields):
        self.live.update(fields, ts=wall())
        ss.save(self.home / "pulso.local", self.live)

    def test_exige_reserva_actual_y_una_sola_solicitud(self):
        with self.assertRaises(Invalid):
            ss.grant(ss.info())
        for invalid in ("x", "", None, 0, self.sid):
            with self.assertRaises(Invalid):
                reserva.request(invalid)
        reserva.request(self.ref)
        self.assertTrue(reserva.requested(self.sid, self.ref))
        self.assertFalse(reserva.requested(self.sid + "a", self.ref))
        with self.assertRaises(Invalid):
            reserva.request(self.ref)
        with patch.object(reserva, "wall", return_value=wall() + 16000):
            self.assertFalse(reserva.requested(self.sid, self.ref))

    def test_inicio_con_cancelacion_pendiente_denegado(self):
        ss.cancel()
        with self.assertRaises(Invalid):
            reserva.request(self.ref)

    def test_inicio_solo_despues_de_revalidar(self):
        def notify(**fields):
            self.update(**fields)
            if fields.get("state") == "preparado":
                reserva.request(fields["reservation"])

        verify = Mock()
        self.assertIsNotNone(reserva.wait(self.sid, Event(), notify, verify, 0))
        self.assertEqual(verify.call_count, 2)
        self.assertFalse((self.home / "comenzar.local").exists())
        self.assertEqual(ss.info()["state"], "inicio")

    def test_expiracion_sin_consumo(self):
        with patch.object(reserva, "LIFETIME", 0):
            self.assertIsNone(reserva.wait(self.sid, Event(), self.update, Mock(), 0))
        self.assertFalse((self.home / "libros").exists())

    def test_no_acepta_una_senal_de_otra_reserva(self):
        reserva.request(self.ref)
        stop = Event()
        stop.set()
        self.assertIsNone(reserva.wait(self.sid, stop, self.update, Mock(), 0))
        self.assertFalse((self.home / "comenzar.local").exists())

    def test_archivo_vacio_y_sondas_actuales(self):
        y = Mock(run="123456789abc")
        record = dict(run=y.run, available=True, packets=0, tc_pending=0)
        y.estado.return_value = record
        g = Mock()
        status = dict(
            servicio=True,
            interfaces=dict(zabbix=True, wazuh=True),
            wazuh=dict(agente=True),
            zabbix=dict(valid=True),
        )
        g.estado.return_value = status
        access = Mock()
        reserva.verify(g, y, access, True)
        for obj, key, value in [
            (record, "packets", 1),
            (record, "tc_pending", 1),
            (record, "run", "otro"),
            (record, "available", False),
            (status, "servicio", False),
            (status["interfaces"], "zabbix", False),
            (status["zabbix"], "valid", False),
            (status["interfaces"], "wazuh", False),
            (status["wazuh"], "agente", False),
        ]:
            with self.subTest(key=key), patch.dict(obj, {key: value}), self.assertRaises(Invalid):
                reserva.verify(g, y, access, True)
        access.provider.side_effect = OSError
        with self.assertRaises(OSError):
            reserva.verify(g, y, access, False)

    def test_callback_local_sin_resolucion_inversa(self):
        from http.server import BaseHTTPRequestHandler

        from integraciones.tierra.acceso import CallbackServer

        with (
            patch("socket.getfqdn", side_effect=AssertionError),
            CallbackServer(("127.0.0.1", 0), BaseHTTPRequestHandler) as callback,
        ):
            self.assertEqual(callback.server_name, "127.0.0.1")
            self.assertGreater(callback.server_port, 0)

    def test_perfil_profesional_y_seleccion(self):
        desk = Welcome()
        with (
            patch.object(
                desk, "read", return_value=dict(ready=True, professional=True, playing=False)
            ),
            patch("socl.campus.escritorio.spawn") as spawn,
        ):
            data = dict(
                action="prepare", profile="Essential", code="NOM", mode="Guiada", delay=0, variant=0
            )
            with self.assertRaises(ValueError):
                desk.perform(data)
            with self.assertRaises(ValueError):
                desk.perform(dict(data, profile="Operations", code="CYB-01"))
            spawn.assert_not_called()
            desk.perform(dict(data, profile="Cyber Range", code="CYB-01", panel=True))
            args = spawn.call_args.args[0]
            self.assertEqual(args[0], "preparar")
            self.assertIn("--panel", args)
            self.assertIn("CYB-01", args)
