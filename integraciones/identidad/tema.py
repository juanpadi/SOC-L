"""Publicar la identidad de Austral en el portal de autenticación de SOCL."""

from hashlib import sha256
from http.client import HTTPException

from socl.frontend import BRAND, ICONS

from . import HERE, KC, safe
from .admin import AdminError, request


def publicar():
    """El nombre del tema forma parte de las URL que Keycloak permite cachear."""
    if not safe(KC / "themes").is_dir():
        raise ValueError("Instalá Keycloak antes de publicar el tema de acceso.")
    login = HERE / "login"
    files = {"resources/" + name: (BRAND / name).read_bytes() for name in ICONS}
    files["resources/austral.css"] = (login / "austral.css").read_bytes()
    files["theme.properties"] = (login / "theme.properties").read_bytes()
    version = sha256(b"".join(files.values())).hexdigest()[:12]
    theme = "socl-austral-" + version
    dest = safe(KC / "themes" / theme / "login")
    safe(dest / "resources").mkdir(parents=True, exist_ok=True)
    for name, data in files.items():
        path = safe(dest / name)
        if not path.exists() or path.read_bytes() != data:
            path.write_bytes(data)
    return theme


def activar(theme):
    """Cambiar únicamente el tema de acceso del ámbito socl, también en instalaciones previas."""
    realm = request("GET", "")
    if not isinstance(realm, dict):
        raise ValueError("Keycloak no devolvió la configuración del ámbito.")
    if realm.get("loginTheme") != theme:
        request("PUT", "", {"loginTheme": theme})


def actualizar_al_iniciar():
    """Una incidencia de publicación o de gestión no debe detener el inicio de sesión."""
    try:
        activar(publicar())
    except (OSError, ValueError, KeyError, HTTPException, AdminError) as exc:
        print(
            f"No se pudo actualizar el tema de acceso de SOCL ({type(exc).__name__}).", flush=True
        )


if __name__ == "__main__":
    activar(publicar())
    print("Tema de acceso de SOCL actualizado.")
