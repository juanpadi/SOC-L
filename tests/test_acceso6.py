"""El ámbito del turno no otorga operación en la aplicación inicial."""

import unittest
from pathlib import Path
from unittest.mock import patch

from integraciones.identidad import cuentas
from socl import oidc
from socl.avanzado.acceso import CLIENT, Access
from socl.avanzado.archivo import ROOT, Invalid
from tests.temporales import TemporaryDirectory


class Ambitos(unittest.TestCase):
    def test_grupo_exclusivo(self):
        claims = dict(groups=["socl-turno"])
        self.assertEqual(oidc.role(claims, client=CLIENT), "turno")
        with self.assertRaises(oidc.Denied):
            oidc.role(claims)
        for name in ("socl-operador", "socl-observador", "yamcs-lectura"):
            groups = ["socl-turno", name]
            with self.assertRaises(oidc.Denied):
                oidc.role(dict(groups=groups), client=CLIENT)
            with self.assertRaises(ValueError):
                cuentas._groups(groups)

    def test_asignacion_por_grupo_y_sujeto(self):
        tmp = ROOT / ".local/tmp"
        tmp.mkdir(parents=True, exist_ok=True)
        with TemporaryDirectory(dir=tmp) as root:
            access = Access(Path(root))
            with self.assertRaises(Invalid):
                access.resolve("directora", "turno")
            with self.assertRaises(Invalid):
                access.assign("directora", ["director", "controller"], scope="turno")
            access.assign("directora", ["director"], scope="turno")
            self.assertEqual(access.resolve("directora", "turno")[1], ["director"])
            self.assertEqual(access.resolve("directora", "observador")[1], ["observer"])
            with self.assertRaises(Invalid):
                access.resolve("directora", "operador")
            with self.assertRaises(Invalid):
                access.resolve("otra-persona", "turno")

    def test_alta_nominal_sin_acceso_previo(self):
        tmp = ROOT / ".local/tmp"
        tmp.mkdir(parents=True, exist_ok=True)
        with (
            TemporaryDirectory(dir=tmp) as root,
            patch.object(cuentas, "reservation", return_value=Path(root) / "marca"),
            patch.object(cuentas, "_check_local"),
            patch.object(cuentas.admin, "find", return_value=None),
            patch.object(cuentas.admin, "create", return_value="nuevo") as create,
            patch.object(cuentas.admin, "request") as request,
            patch("builtins.input", return_value="socl-turno"),
            patch("builtins.print"),
        ):
            group = dict(id="grupo", path="/socl-turno")
            request.side_effect = [[group], [], None, [group]]
            cuentas.manage("alta", "instructor.local")
            self.assertEqual(create.call_args.args[:2], ("instructor.local", []))
            self.assertTrue(create.call_args.kwargs["temporary"])
            request.assert_any_call("PUT", "/users/nuevo/groups/grupo")

    def test_no_ampliar_permisos(self):
        with patch.object(
            cuentas.admin, "request", return_value=[dict(path="/socl-operador")]
        ) as request:
            with self.assertRaises(ValueError):
                cuentas.link_shift("actual", "grupo")
            request.assert_called_once_with("GET", "/users/actual/groups")
