"""Cliente confidencial de Yamcs. Sólo el aprovisionamiento usa la API administrativa."""

import json
import re
import secrets
from urllib.parse import urlencode

from . import BASE, URL, _active, _safe, _url, _write
from . import instalar as instalar_servidor

ISSUER = "http://127.0.0.4:18082/realms/socl"
ENDPOINT = ISSUER + "/protocol/openid-connect"
EMERGENCIA = (
    URL
    + "/auth/authorize?"
    + urlencode(
        {
            "client_id": "yamcs-web",
            "state": "Lw",
            "response_mode": "query",
            "response_type": "code",
            "scope": "openid",
            "redirect_uri": URL + "/cb",
        }
    )
)


def _cliente(home):
    return "yamcs" if _safe(home) == BASE else "yamcs-ensayo"


def _config(home, secret):
    url = _url(home)
    return {
        "clientId": _cliente(home),
        "enabled": True,
        "protocol": "openid-connect",
        "publicClient": False,
        "clientAuthenticatorType": "client-secret",
        "secret": secret,
        "standardFlowEnabled": True,
        "directAccessGrantsEnabled": False,
        "implicitFlowEnabled": False,
        "serviceAccountsEnabled": False,
        "fullScopeAllowed": False,
        "defaultClientScopes": ["basic", "profile"],
        "optionalClientScopes": [],
        "redirectUris": [url + "/oidc-browser-callback"],
        "webOrigins": [],
        "attributes": {
            "post.logout.redirect.uris": url + "/",
            "backchannel.logout.url": url + "/openid/backchannel-logout",
            "backchannel.logout.session.required": "true",
            "access.token.lifespan": "120",
        },
        "protocolMappers": [
            {
                "name": "grupos-yamcs",
                "protocol": "openid-connect",
                "protocolMapper": "oidc-group-membership-mapper",
                "config": {
                    "claim.name": "socl_groups",
                    "full.path": "true",
                    "id.token.claim": "true",
                    "access.token.claim": "false",
                    "userinfo.token.claim": "false",
                },
            }
        ],
    }


def _clave(home):
    key = _safe(home / "oidc.key")
    if key.stat().st_nlink != 1:
        raise ValueError("La clave requiere un archivo privado.")
    value = key.read_text(encoding="ascii")
    if not re.fullmatch("[a-zA-Z0-9_-]{48}", value):
        raise ValueError("Clave de Yamcs no válida.")
    return value


def configurar(home, policy):
    """Generar configuración local también al reinstalar sin conexión a Keycloak."""
    security = {
        "enabled": True,
        "guest": {"superuser": False},
        "accessTokenLifespan": 60000,
        "authModules": [
            {
                "class": "ConsultaOIDC",
                "args": {
                    "issuer": ISSUER,
                    "authorizationEndpoint": ENDPOINT + "/auth",
                    "tokenEndpoint": ENDPOINT + "/token",
                    "endSessionEndpoint": ENDPOINT + "/logout",
                    "jwksUri": ENDPOINT + "/certs",
                    "clientId": _cliente(home),
                    "clientSecret": _clave(home),
                    "scope": "openid",
                    "attributes": {
                        "name": ["sub"],
                        "displayName": ["preferred_username"],
                        "email": [],
                    },
                },
            },
            {
                "class": "org.yamcs.security.YamlAuthModule",
                "args": {
                    "required": False,
                    "hasher": "org.yamcs.security.PBKDF2PasswordHasher",
                },
            },
        ],
    }
    _write(home / "etc/security.yaml", json.dumps(security).encode())
    return (
        policy
        + b'\ngrant { permission java.net.SocketPermission "127.0.0.4:18082", "connect"; };\n'
    )


def instalar(home=BASE):
    from integraciones.identidad import admin

    if _active(home):
        raise RuntimeError("Detené Yamcs antes de configurar la identidad.")
    _safe(home).mkdir(parents=True, exist_ok=True)
    key = _safe(home / "oidc.key")
    value = _clave(home) if key.exists() else secrets.token_urlsafe(36)
    uid = admin.client(_config(home, value))
    provisioned = admin.request("GET", "/clients/" + uid + "/client-secret")["value"]
    if not secrets.compare_digest(provisioned, value):
        raise ValueError("Keycloak no confirmó la clave de Yamcs.")
    if not key.exists():
        _write(key, value.encode())
    instalar_servidor(home)
    return uid


if __name__ == "__main__":
    instalar()
    print("Yamcs preparado para el inicio de sesión con Keycloak.")
