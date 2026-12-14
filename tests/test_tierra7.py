"""Controles locales del adaptador. La integración se verifica con WSL en la aceptación."""

import base64
import json
import unittest
from pathlib import Path
from unittest.mock import Mock, patch

from integraciones.tierra import entorno
from integraciones.tierra.recepcion import Estacion, metrics, now
from socl.ubicacion import en_unidad_local
from tests.temporales import TemporaryDirectory


class PruebasTierra7(unittest.TestCase):
    def setUp(self):
        self.channel = Mock()
        self.t = Estacion(self.channel, Path("aula-local"), False)

    def test_payload_requires_exact_nonempty_response(self):
        body = bytes(range(256)) * 3 + bytes(range(186))
        encoded = base64.b64encode(body).decode("ascii")
        self.channel.call.side_effect = [
            {"payload": encoded},
            {"payload": None},
            {"payload": "*"},
            {"payload": base64.b64encode(body[:-1]).decode("ascii")},
            BrokenPipeError(),
            TimeoutError(),
        ]
        self.assertEqual(self.t.transita(body), body)
        for _ in range(5):
            self.assertIsNone(self.t.transita(body))
        self.assertEqual(self.channel.call.call_count, 6)
        state = self.t.estado()
        self.assertEqual((state["paquetes_tm"], state["fallos_tm"]), (1, 5))
        self.assertGreater(state["ultimo"], 0)
        self.channel.call.assert_called_with("trama", payload=encoded, timeout=4)

    def test_short_checks_are_not_telemetry(self):
        self.channel.call.return_value = {"payload": "AQ=="}
        self.assertEqual(self.t.transita(b"\x01"), b"\x01")
        state = self.t.estado()
        self.assertIsNone(state["ultimo"])
        self.assertEqual((state["recibidos"], state["paquetes_tm"]), (1, 0))
        for bad in (b"", b"x" * 2049, None, "texto", 1):
            with self.assertRaises(ValueError):
                self.t.transita(bad)
        self.assertEqual(self.channel.call.call_count, 1)

    def test_no_admin_in_unattended(self):
        with self.assertRaises(PermissionError):
            self.t.aceptar(lambda _: self.fail())
        with self.assertRaises(PermissionError):
            self.t.terminal()
        with self.assertRaises(PermissionError):
            self.t.call("detener")
        self.channel.call.assert_not_called()

    def test_freshness_and_no_leaking_mutable_state(self):
        self.t._view.update(activo=True, servicio=True, sonda=now())
        self.t._view["zabbix"].update(valid=True, measured=now() // 1000 - 13)
        state = self.t.estado()
        self.assertTrue(state["servicio"])
        self.assertFalse(state["zabbix"]["valid"])
        state["wazuh"]["alerts"].append({"rule": "falso"})
        self.assertFalse(self.t.estado()["wazuh"]["alerts"])
        self.t._view["sonda"] -= 10000
        self.assertFalse(self.t.estado()["activo"])
        self.assertFalse(self.t.estado()["servicio"])

    def test_context_and_loss_of_contact(self):
        self.t.contexto(False, False, None, 52, 4, {"COR": True, "USH": False, "CAN": True})
        sample = metrics(self.t.estado()["contexto"], 12, 3)
        self.assertEqual(
            sample,
            dict(
                contacto=0,
                disponible=0,
                edad=52,
                edad_valida=1,
                errores=4,
                cordoba=1,
                ushuaia=0,
                canarias=1,
                recibidos=12,
                perdidos=3,
            ),
        )
        self.t.contexto(True, True, "COR")
        sample = metrics(self.t.estado()["contexto"], 1, 0)
        self.assertEqual(sample["edad_valida"], 0)
        self.assertNotIn("edad", sample)
        for invalid in (float("inf"), float("nan"), True, -1, "dos"):
            with self.assertRaises(ValueError):
                self.t.contexto(True, True, "COR", edad=invalid)
        with self.assertRaises(ValueError):
            self.t.contexto(True, True, "COR", errores=-1)

    def test_shutdown_cuts_transport(self):
        self.t._done.set()
        self.assertIsNone(self.t.transita(b"prueba"))
        self.channel.call.assert_not_called()

    def test_manual_investigation_and_collector_share_one_projection(self):
        event = {"event_id": "2" * 32}
        self.t._publish_factor(event)
        self.t._publish_factor(event)
        self.channel.call.assert_called_once_with("identidad", event=event)

    def test_audit_actions_deduplicate_when_identity_is_polled(self):
        directory = Mock()
        directory.state.return_value = {
            "logout_audit": True,
            "update_audit": True,
            "enabled": False,
            "sessions": 0,
        }
        t = Estacion(self.channel, Path("identidad"), True, directory)
        t._refresh_id()
        t._refresh_id()
        self.assertEqual(
            [call.kwargs["event"] for call in self.channel.call.call_args_list],
            ["SESION_REVOCADA", "CUENTA_ACTUALIZADA"],
        )
        self.assertEqual(t.estado()["identidad"], directory.state.return_value)

    def test_private_report_is_separate_and_excludes_login_material(self):
        base = entorno.ROOT / ".local/tmp"
        self.assertTrue(en_unidad_local(base))
        self.assertEqual(base.resolve(), base)
        base.mkdir(parents=True, exist_ok=True)
        with (
            TemporaryDirectory(dir=base) as name,
            patch.object(entorno, "BASE7", Path(name)),
        ):
            t = Estacion(self.channel, Path(name), True)
            t._evidence = {"login": ("marcador_no_publicable", "clave_sintetica")}
            t._record({"C": {"ok": False}})
            report = (Path(name) / "resultado.json").read_text("utf-8")
            self.assertNotIn("marcador_no_publicable", report)
            self.assertNotIn("clave_sintetica", report)
            self.assertTrue(json.loads(report)["validation"])
            with self.assertRaises(FileExistsError):
                t._record({})
