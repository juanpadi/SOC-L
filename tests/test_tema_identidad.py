"""Publicación del tema de acceso sin tocar la instalación ni las cuentas de Keycloak."""

import unittest
from pathlib import Path
from unittest.mock import call, patch

from integraciones import identidad
from integraciones.identidad import tema
from tests.temporales import TemporaryDirectory


class LoginTheme(unittest.TestCase):
    def setUp(self):
        temp = Path(__file__).resolve().parents[1] / ".local" / "tmp"
        temp.mkdir(parents=True, exist_ok=True)
        self.base = Path(self.enterContext(TemporaryDirectory(dir=temp)))
        self.enterContext(patch.object(identidad, "BASE", self.base))
        self.enterContext(patch.object(tema, "KC", self.base / "keycloak"))
        self.themes = tema.KC / "themes"
        self.themes.mkdir(parents=True)

    def test_inherited_login_uses_central_resources(self):
        name = tema.publicar()
        self.assertRegex(name, r"^socl-austral-[a-f0-9]{12}$")
        login = self.themes / name / "login"
        props = dict(
            line.split("=", 1)
            for line in (login / "theme.properties").read_text().splitlines()
            if line
        )
        self.assertEqual(props["parent"], "keycloak.v2")
        icons = [props["favicons." + key] for key in props["favicons.order"].split(",")]
        self.assertEqual(icons, ["austral-32.png", "austral.svg", "austral-180.png"])
        self.assertEqual(props["favicons.touch.rel"], "apple-touch-icon")
        for file in tema.ICONS:
            self.assertEqual(
                (login / "resources" / file).read_bytes(), (tema.BRAND / file).read_bytes()
            )
        self.assertEqual(tema.publicar(), name)

    def test_change_of_image_changes_public_url(self):
        first = tema.publicar()
        source = self.base / "brand"
        source.mkdir()
        for file in tema.ICONS:
            (source / file).write_bytes((tema.BRAND / file).read_bytes())
        with patch.object(tema, "BRAND", source):
            self.assertEqual(tema.publicar(), first)
            with (source / "austral.svg").open("ab") as svg:
                svg.write(b"\n")
            self.assertNotEqual(tema.publicar(), first)

    def test_change_only_login_theme_once(self):
        name = tema.publicar()
        with patch.object(tema, "request", return_value={"loginTheme": "keycloak.v2"}) as api:
            tema.activar(name)
            self.assertEqual(
                api.call_args_list, [call("GET", ""), call("PUT", "", {"loginTheme": name})]
            )
            api.reset_mock()
            api.return_value = {"loginTheme": name}
            tema.activar(name)
            api.assert_called_once_with("GET", "")

    def test_unavailable_admin_does_not_stop_login(self):
        with (
            patch.object(tema, "request", side_effect=tema.AdminError(503, "GET")),
            patch("builtins.print") as notice,
        ):
            tema.actualizar_al_iniciar()
            notice.assert_called_once()
