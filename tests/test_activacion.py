"""Pruebas del pasaje de una cuenta local a una identidad personal del centro."""

import io
import json
import secrets
import unittest
from contextlib import closing, redirect_stdout
from pathlib import Path
from unittest.mock import patch

from integraciones.identidad import admin, cuentas
from socl.archive import Archive
from socl.mission import Mission
from socl.web import PASSWORD
from tests.temporales import TemporaryDirectory


class Activation(unittest.TestCase):
    def setUp(self):
        folder = TemporaryDirectory(dir=Path(__file__).resolve().parents[1] / ".local" / "tmp")
        self.addCleanup(folder.cleanup)
        home = Path(folder.name)
        self.store = self.enterContext(closing(Mission(Archive(home)))).store
        self.old = secrets.token_urlsafe(24)
        self.new = secrets.token_urlsafe(24)
        self.store.set_account("piloto", "operador", PASSWORD.hash(self.old))
        self.marker = home / "usuario.uid"
        self.pending = self.marker.with_suffix(".pendiente")
        self.enterContext(patch.object(cuentas, "reservation", return_value=self.marker))
        self.enterContext(patch.object(cuentas, "safe", side_effect=lambda p: p))
        self.output = self.enterContext(redirect_stdout(io.StringIO()))
        self.kc = self.enterContext(patch.object(admin, "request"))
        self.find = self.enterContext(patch.object(admin, "find"))
        self.identity = {"id": "ejemplo", "enabled": False}
        self.find.side_effect = [None, self.identity]
        cuentas.invite(self.store, "piloto", ["yamcs-lectura"])
        self.find.side_effect = None
        self.find.return_value = self.identity

    def test_no_password_or_digest_in_invitation(self):
        method, path, body = self.kc.call_args.args
        self.assertEqual((method, path), ("POST", "/users"))
        self.assertFalse(body["enabled"])
        self.assertNotIn("credentials", body)
        self.assertEqual(body["requiredActions"], ["CONFIGURE_TOTP"])
        self.assertEqual(body["groups"], ["/socl-operador", "/yamcs-lectura"])
        self.assertEqual(
            json.loads(self.pending.read_bytes()), {"role": "operador", "id": "ejemplo"}
        )
        self.assertFalse(self.marker.exists())

    def activate(self, values, answer="s"):
        self.kc.reset_mock()
        self.kc.return_value = [{"name": "socl-operador"}]
        with (
            patch.object(cuentas, "getpass", side_effect=values),
            patch("builtins.input", return_value=answer),
        ):
            cuentas.activate(self.store, "piloto")

    def test_invalid_proof_reuse_or_cancel_leaves_local_access(self):
        for values, answer in [
            (["incorrecta"], "s"),
            ([self.old, self.old], "s"),
            ([self.old, self.new, self.new], "n"),
        ]:
            with self.assertRaises(ValueError):
                self.activate(values, answer)
            self.assertEqual(self.kc.call_count, 1)
            self.assertTrue(self.pending.is_file())
            self.assertFalse(self.marker.exists())
        self.assertEqual(1, self.store.db.execute("SELECT count(*) FROM accounts").fetchone()[0])
        self.store.verify()

    def test_first_activation_reserves_name_and_protects_the_last_operator(self):
        before = self.store.read()["heads"]["tm"]
        self.activate([self.old, self.new, self.new])
        self.assertFalse(self.pending.exists())
        self.assertTrue(self.marker.exists())
        self.assertTrue(self.kc.call_args.args[2]["enabled"])
        self.assertEqual(self.kc.call_args.args[2]["requiredActions"], ["CONFIGURE_TOTP"])
        self.assertEqual(self.kc.call_args_list[-2].args[2]["value"], self.new)
        output = self.output.getvalue()
        self.assertNotIn(self.new, output)
        self.assertNotIn(self.old, output)
        self.assertEqual(
            1,
            self.store.db.execute(
                "SELECT count(*) FROM accounts WHERE role='operador' AND name LIKE 'rescate-%'"
            ).fetchone()[0],
        )
        self.assertEqual(before, self.store.read()["heads"]["tm"])
        self.store.verify()
        with self.assertRaises(ValueError):
            self.activate([self.old])
        self.kc.assert_not_called()

    def test_suspended_or_replaced_identity_cannot_self_activate(self):
        for replacement in ({"id": "otra", "enabled": False}, {"id": "ejemplo", "enabled": True}):
            self.find.return_value = replacement
            with self.assertRaises(ValueError):
                self.activate([])
            self.kc.assert_not_called()

    def test_no_dual_mission_roles_or_implicit_administrators(self):
        for groups in ([], ["socl-operador", "socl-observador"], ["admin"], ["realm-admin"]):
            with self.assertRaises(ValueError):
                cuentas._groups(groups)
        for name in (
            "operador",
            "observador",
            "rescate-prueba",
            "service-account-gestion",
            "ensayo-uno",
        ):
            with self.assertRaises(ValueError):
                cuentas._personal(name)
