"""Pruebas de permisos, proyección y evidencia sin ejecutar WSL ni consultar usuarios."""

import json
import secrets
import unittest
from pathlib import Path
from unittest.mock import Mock, patch

from integraciones.tierra import acceso, ejercicio, entorno, identidad, terminal
from integraciones.tierra.__main__ import names, publish
from socl.ubicacion import en_unidad_local
from tests.temporales import TemporaryDirectory


class Tierra(unittest.TestCase):
    def setUp(self):
        path = entorno.ROOT / ".local/tmp"
        self.assertTrue(en_unidad_local(path))
        self.assertEqual(path.resolve(), path)
        path.mkdir(parents=True, exist_ok=True)
        self.home = Path(self.enterContext(TemporaryDirectory(dir=path)))
        self.enterContext(patch.object(entorno, "BASE", self.home))
        self.directory = Mock(engineer_id="nombre-de-prueba")
        self.profile = {"enabled": True}
        self.groups = [{"path": "/ingenieria-tierra"}]
        self.sessions = [{"clients": {"id": "terminal-aula"}, "id": "referencia"}]
        self.directory.get.side_effect = lambda path: (
            self.groups
            if path.endswith("/groups")
            else self.sessions
            if path.endswith("/sessions")
            else self.profile
        )
        self.op = acceso.Operator(self.directory)

    def test_verify_nominative_roles(self):
        names("ana.seguridad", "ana.tierra")
        for pair in [
            ("misma", "misma"),
            ("admin", "usuario"),
            (identidad.OPERATOR, "test"),
            ("test", "root"),
            ("ana", "no permitido"),
            ("..", ".."),
        ]:
            with self.subTest(pair=pair), self.assertRaises(ValueError):
                names(*pair)
        self.assertNotIn("realm-admin", identidad.ADMIN_ROLES)
        self.assertNotIn("manage-realm", identidad.ADMIN_ROLES)
        self.assertIn("manage-users", identidad.ADMIN_ROLES)
        self.assertIn("view-events", identidad.ADMIN_ROLES)

    def confirm(self, sub="nombre-de-prueba"):
        with patch.object(
            acceso, "request", side_effect=({"access_token": "sintetico"}, {"sub": sub})
        ):
            self.op.confirm("codigo", "verificador")

    def test_engineer_membership_session_lifetime_and_revocation(self):
        with self.assertRaises(PermissionError):
            self.op.require()
        with self.assertRaises(PermissionError):
            self.confirm("otra")
        self.confirm()
        self.op.require()
        for changed in ("enabled", "group", "session", "expiration"):
            with self.subTest(changed=changed):
                self.profile["enabled"] = changed != "enabled"
                self.groups[0]["path"] = (
                    "/operacion" if changed == "group" else "/ingenieria-tierra"
                )
                self.sessions[0]["id"] = "otra" if changed == "session" else "referencia"
                if changed == "expiration":
                    self.op.expires = 0
                with self.assertRaises(PermissionError):
                    self.op.require()

    def test_no_grant_for_other_client_or_ambiguous_session(self):
        self.sessions[0]["clients"] = {"id": "otro"}
        with self.assertRaises(PermissionError):
            self.confirm()
        self.sessions[0]["clients"] = {"id": "terminal-aula"}
        self.sessions *= 2
        with self.assertRaises(PermissionError):
            self.confirm()

    def test_only_synthetic_mfa_for_this_user(self):
        account = object.__new__(identidad.Directory)
        account.folder = self.home
        account.target = "00000000-0000-0000-0000-000000000001"
        account.salt = secrets.token_bytes(32)
        raw = {
            "timestamp": "2026-12-13T16:58:12.111-03:00",
            "loggerName": "org.keycloak.events",
            "message": 'type="UPDATE_TOTP", realmId="123", realmName="aula", clientId="account-console", userId="'
            + account.target
            + '", username="omitir", ipAddress="127.0.0.6"',
        }
        log = self.home / "keycloak.log"
        for src, dst in [
            ("aula", "socl"),
            ("UPDATE_TOTP", "LOGIN"),
            ("org.keycloak.events", "otro"),
            (account.target, "otro"),
        ]:
            log.write_text(json.dumps(raw).replace(src, dst) + "\n")
            with self.assertRaises(RuntimeError):
                account.projected()
        log.write_text(json.dumps(raw) + "\n")
        event = account.projected()
        self.assertEqual(event["observed_at"], "2026-12-13T19:58:12.111Z")
        self.assertEqual(
            set(event),
            {"idp_realm", "idp_action", "socl_stream", "observed_at", "actor_ref", "event_id"},
        )
        self.assertNotEqual(event["event_id"], event["actor_ref"])
        for text in ("omitir", account.target, "127.0.0.6"):
            self.assertNotIn(text, str(event))

    def test_no_shell_or_automatic_effects(self):
        self.assertFalse(
            {"shell", "run", "detener", "artefacto", "exec", "ip", "shutdown"} & terminal.ALLOWED
        )
        self.assertTrue(terminal.CHANGE <= terminal.ALLOWED)
        self.assertEqual(terminal.CHANGE, {"recuperar", "aislar", "cuarentena", "reconectar"})
        with (
            patch.object(entorno, "WSL", ["wsl.exe"]),
            self.assertRaises(ValueError),
            entorno.aula("prueba"),
        ):
            self.fail("No puede continuar en otra distribución.")

    def test_no_unsigned_provider_decision(self):
        initial = {"sessions": 1, "enabled": True}
        end = {"sessions": 0, "enabled": False, "logout_audit": True, "update_audit": True}
        alert = {"rule": "110725", "timestamp": "2026-12-13"}

        def case(**kw):
            return ejercicio.identity(initial, end | kw, alert, 204, 204, True, True)["ok"]

        self.assertTrue(case())
        self.assertFalse(case(enabled=True))
        self.assertFalse(case(sessions=1))
        self.assertFalse(case(logout_audit=False))
        self.assertFalse(ejercicio.identity(initial, end, alert, 204, 204, False, True)["ok"])
        self.assertFalse(ejercicio.identity(initial, end, alert, 204, 204, True, False)["ok"])

    def test_service_cannot_close_from_an_old_check_or_network_failure(self):
        failure = dict(at=100, value=0, problem=True)
        diagnosis = dict(process=False, link=True, http=False, listening=False, log_lines=3)
        ok = dict(process=True, http=True, listening=True)
        after = dict(at=108, value=1, problem=False)
        self.assertTrue(ejercicio.service(failure, diagnosis, ok, after)["ok"])
        self.assertFalse(ejercicio.service(failure, diagnosis, ok, after | {"at": 100})["ok"])
        self.assertFalse(ejercicio.service(failure, diagnosis | {"link": False}, ok, after)["ok"])
        self.assertFalse(ejercicio.service(failure, diagnosis, ok, after | {"problem": True})["ok"])

    def test_endpoint_needs_isolation_and_evidence(self):
        created = {"sha256": "e" * 64}
        alert = {"rule": "554", "timestamp": "a"}
        off = dict(link=False, http=False, process=True, listening=True)
        hold = dict(absent=True, intact=True)
        on = dict(link=True, http=True)
        remove = {"rule": "553", "timestamp": "b"}
        monitor = dict(value=1, problem=False)
        self.assertTrue(ejercicio.endpoint(created, alert, off, hold, on, remove, monitor)["ok"])
        for bad in (off | {"process": False}, off | {"http": True}, off | {"link": True}):
            self.assertFalse(
                ejercicio.endpoint(created, alert, bad, hold, on, remove, monitor)["ok"]
            )
        self.assertFalse(
            ejercicio.endpoint(created, alert, off, hold | {"intact": False}, on, remove, monitor)[
                "ok"
            ]
        )

    def test_paths_and_immutable_per_session_copy(self):
        with self.assertRaises(ValueError):
            entorno.safe(self.home.parent / "ajeno")
        dest = self.home / "prueba"
        dest.mkdir()
        sample = dict(schema="socl.ground.v1", validation=True, cases={})
        with patch("integraciones.tierra.__main__.BASE", self.home):
            publish(dest, sample)
            with self.assertRaises(FileExistsError):
                publish(dest, {"validation": False})
        self.assertEqual(json.loads((self.home / "resultado.json").read_bytes()), sample)
        self.assertEqual(json.loads((dest / "resultado.json").read_bytes()), sample)
        self.assertFalse((self.home / "aula.json").exists())
        second = self.home / "manual"
        second.mkdir()
        with patch("integraciones.tierra.__main__.BASE", self.home):
            with self.assertRaises(ValueError):
                publish(second, {"validation": "false"})
            publish(second, sample | {"validation": False})
        self.assertEqual(
            (self.home / "validacion.json").read_bytes(), (dest / "resultado.json").read_bytes()
        )
        for name in ("aula.json", "resultado.json"):
            self.assertEqual(
                (self.home / name).read_bytes(), (second / "resultado.json").read_bytes()
            )

    def console(self, choices, scenario, channel):
        login = Mock()
        login.wait.return_value = True
        self.directory.engineer = "nominal"
        with (
            patch.object(terminal, "connect") as connect,
            patch("builtins.input", side_effect=choices),
            patch("builtins.print"),
        ):
            connect.return_value.__enter__.return_value = login
            return terminal.interactive(channel, self.directory, self.op, scenario, self.home)

    def test_intervention_cancelled_or_revoked_while_awaiting_reason(self):
        channel = Mock()
        self.confirm()
        self.console(["recuperar", "", "salir"], "libre", channel)
        channel.call.assert_not_called()
        self.assertFalse((self.home / "decisiones.jsonl").exists())

        def revoke():
            yield "recuperar"
            self.sessions.clear()
            yield "Autorización retirada"

        self.console(revoke(), "libre", channel)
        channel.call.assert_not_called()
        last = json.loads((self.home / "bitacora.jsonl").read_text().splitlines()[-1])
        self.assertFalse(last["ok"])
        self.assertEqual(last["action"], "recuperar")

    def test_cannot_reconnect_before_custody_or_verify_stale_data(self):
        self.confirm()
        channel = Mock()
        channel.call.side_effect = [
            {"sha256": "b" * 64},
            {"alerts": []},
            {"age_s": 12, "valid": True, "measured": 100},
            {"http": True},
        ]
        result = self.console(
            ["reconectar", "Autorizado", "verificar", "salir"], "integridad", channel
        )
        self.assertEqual(result, {})
        self.assertEqual(
            [call.args[0] for call in channel.call.call_args_list],
            ["artefacto", "wazuh", "zabbix", "estado"],
        )
        events = [
            json.loads(row) for row in (self.home / "bitacora.jsonl").read_text().splitlines()
        ]
        self.assertEqual(
            [row["action"] for row in events if not row["ok"]], ["reconectar", "verificar"]
        )
