"""Registro del cliente SAML del Dashboard. Sólo intercambia certificados públicos."""

import base64
import json
import subprocess
from pathlib import Path

from integraciones.laboratorio.linux import WSL, check_guest

CLIENT = "socl-wazuh"
GROUP = "wazuh-lectura"
DASHBOARD = "https://localhost:18443"
ACS = DASHBOARD + "/_opendistro/_security/saml/acs"
SLO = DASHBOARD + "/_opendistro/_security/saml/logout"


def certificate(value):
    data = base64.b64decode(value, validate=True)
    if not 256 <= len(data) <= 16384 or data[:1] != b"0":
        raise ValueError("Certificado del laboratorio inválido.")
    return value


def client_config(cert):
    return {
        "clientId": CLIENT,
        "name": "Wazuh · Consulta",
        "protocol": "saml",
        "enabled": True,
        "frontchannelLogout": True,
        "baseUrl": DASHBOARD + "/",
        "redirectUris": [ACS, SLO],
        "fullScopeAllowed": False,
        "defaultClientScopes": [],
        "optionalClientScopes": [],
        "attributes": {
            "saml_assertion_consumer_url_post": ACS,
            "saml_single_logout_service_url_redirect": SLO,
            "saml.client.signature": "true",
            "saml.signing.certificate": certificate(cert),
            "saml.server.signature": "true",
            "saml.assertion.signature": "true",
            "saml.signature.algorithm": "RSA_SHA256",
            "saml.authnstatement": "true",
            "saml_name_id_format": "persistent",
            "saml_force_name_id_format": "true",
            "saml.assertion.lifespan": "120",
        },
        "protocolMappers": [
            {
                "name": "SOCL · Rol de lectura del Dashboard",
                "protocol": "saml",
                "protocolMapper": "saml-role-list-mapper",
                "config": {
                    "attribute.name": "Roles",
                    "attribute.nameformat": "Basic",
                    "single": "true",
                },
            }
        ],
    }


def bind_role(request, client_id):
    # El cliente sólo incluye sus propios roles. Un grupo del realm llamado "admin"
    # no puede convertirse en la función de administrador del índice.
    groups = [g for g in request("GET", "/groups") if g["name"] == GROUP]
    if len(groups) != 1:
        raise ValueError("Debe existir un grupo raíz wazuh-lectura.")
    roles = f"/clients/{client_id}/roles"
    existing = request("GET", roles)
    if existing and [item["name"] for item in existing] != [GROUP]:
        raise ValueError("El cliente Wazuh no admite roles adicionales.")
    if not existing:
        request("POST", roles, {"name": GROUP, "composite": False})
    role = request("GET", roles + "/" + GROUP)
    if role["composite"] or not role["clientRole"]:
        raise ValueError("Se exige un único rol simple de cliente.")
    mapping = f"/groups/{groups[0]['id']}/role-mappings/clients/{client_id}"
    if not any(item["id"] == role["id"] for item in request("GET", mapping)):
        request("POST", mapping, [role])


def verify_client(client):
    mappers = client.get("protocolMappers", [])
    if (
        client["clientId"] != CLIENT
        or client["protocol"] != "saml"
        or client.get("fullScopeAllowed") is not False
        or client.get("defaultClientScopes")
        or client.get("optionalClientScopes")
        or set(client["redirectUris"]) != {ACS, SLO}
        or len(mappers) != 1
        or mappers[0]["protocolMapper"] != "saml-role-list-mapper"
        or mappers[0]["config"]["attribute.name"] != "Roles"
    ):
        raise ValueError("Ámbito inesperado del cliente SAML de Wazuh.")


def guest(operation, data=b""):
    return (
        subprocess.run(
            [*WSL, "python3", "-B", "/opt/socl/wazuh/saml.py", operation],
            input=data,
            check=True,
            stdout=subprocess.PIPE,
            timeout=160,
        )
        .stdout.decode()
        .strip()
    )


def instalar():
    from integraciones.identidad import admin

    check_guest()
    for script in ("saml.py", "rbac.py", "configurar.py"):
        source = Path(__file__).with_name(script)
        subprocess.run(
            [
                *WSL,
                "bash",
                "-ec",
                'test "$(cat /etc/socl/entorno)" = SOCL-Lab-v1; '
                'cd /opt/socl/wazuh; test -f control.py; cat > "$1.nuevo"; mv -fT "$1.nuevo" "$1"',
                "--",
                script,
            ],
            input=source.read_bytes().replace(b"\r\n", b"\n"),
            check=True,
            timeout=30,
        )
    keys = admin.request("GET", "/keys")
    active = [
        k
        for k in keys["keys"]
        if k["kid"] == keys["active"]["RS256"] and k["status"] == "ACTIVE" and k["use"] == "SIG"
    ]
    if len(active) != 1:
        raise ValueError("Falta una clave RS256 activa del realm socl.")
    public = certificate(active[0]["certificate"])
    for client in admin.request("GET", "/clients?clientId=" + CLIENT):
        verify_client(client)
    uid = admin.client(client_config(guest("certificado")))
    verify_client(admin.request("GET", "/clients/" + uid))
    bind_role(admin.request, uid)
    result = json.loads(guest("activar", public.encode("ascii")))
    if not all(result.values()):
        raise RuntimeError("Wazuh no confirmó la configuración dual.")
    return result


if __name__ == "__main__":
    print(json.dumps(instalar()))
