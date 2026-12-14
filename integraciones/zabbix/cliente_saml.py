"""Registro del SP de Zabbix en el realm local. Nunca transporta la clave privada del SP."""

import base64
import json
import subprocess
from pathlib import Path

from integraciones.laboratorio.linux import WSL

SP = "http://127.0.0.3:18081/index_sso.php"
ACS = SP + "?acs"
SLS = SP + "?sls"


def certificate(value):
    """El formato de Keycloak es DER en base64 sin la envoltura PEM."""
    raw = base64.b64decode(value, validate=True)
    if not 256 <= len(raw) <= 16384 or raw[:1] != b"0":
        raise ValueError("Certificado SAML inválido.")
    return value


def cliente(certificado_sp):
    cert = certificate(certificado_sp)
    return {
        "clientId": SP,
        "name": "Zabbix · Consulta",
        "protocol": "saml",
        "enabled": True,
        "frontchannelLogout": True,
        "baseUrl": SP,
        "redirectUris": [ACS, SLS],
        "fullScopeAllowed": False,
        "defaultClientScopes": [],
        "optionalClientScopes": [],
        "attributes": {
            "saml_assertion_consumer_url_post": ACS,
            "saml_single_logout_service_url_redirect": SLS,
            "saml.client.signature": "true",
            "saml.signing.certificate": cert,
            "saml.server.signature": "true",
            "saml.assertion.signature": "true",
            "saml.signature.algorithm": "RSA_SHA256",
            "saml.encrypt": "true",
            "saml.encryption.certificate": cert,
            "saml.encryption.algorithm": "http://www.w3.org/2009/xmlenc11#aes256-gcm",
            # xmlseclibs en PHP 8.3 usa el padding OAEP clásico de OpenSSL.
            "saml.encryption.keyAlgorithm": "http://www.w3.org/2001/04/xmlenc#rsa-oaep-mgf1p",
            "saml.encryption.digestMethod": "http://www.w3.org/2000/09/xmldsig#sha1",
            "saml.authnstatement": "true",
            "saml_name_id_format": "persistent",
            "saml_force_name_id_format": "true",
            "saml.assertion.lifespan": "120",
        },
        "protocolMappers": [
            {
                "name": "SOCL · Identificador inmutable",
                "protocol": "saml",
                "protocolMapper": "saml-user-property-mapper",
                "config": {
                    "user.attribute": "id",
                    "attribute.name": "kc_id",
                    "attribute.nameformat": "Basic",
                },
            },
            {
                "name": "SOCL · Grupos del laboratorio",
                "protocol": "saml",
                "protocolMapper": "saml-group-membership-mapper",
                "config": {
                    "attribute.name": "groups",
                    "attribute.nameformat": "Basic",
                    "single": "true",
                    "full.path": "false",
                },
            },
        ],
    }


def idp_cert(keys):
    active = keys["active"]["RS256"]
    matches = [
        k
        for k in keys["keys"]
        if k["kid"] == active and k["status"] == "ACTIVE" and k["use"] == "SIG"
    ]
    if len(matches) != 1:
        raise ValueError("Se requiere una clave activa de firma RS256 del realm SOCL.")
    return certificate(matches[0]["certificate"])


def guest(action, data=b""):
    script = "/opt/socl/zabbix/saml.py"
    proc = subprocess.run(
        [*WSL, "python3", "-B", script, action],
        input=data,
        check=True,
        capture_output=True,
        timeout=60,
    )
    return proc.stdout.decode().strip()


def instalar():
    from integraciones.identidad import admin

    source = Path(__file__).with_name("saml.py")
    subprocess.run(
        [
            *WSL,
            "bash",
            "-ec",
            'test "$(cat /etc/socl/entorno)" = SOCL-Lab-v1; '
            "test -r /opt/socl/zabbix/configurar.py; cat > /opt/socl/zabbix/saml.py",
        ],
        input=source.read_bytes().replace(b"\r\n", b"\n"),
        timeout=30,
        check=True,
    )
    cert = idp_cert(admin.request("GET", "/keys"))
    admin.client(cliente(guest("certificado")))
    result = json.loads(guest("activar", cert.encode("ascii")))
    if not result or not all(result.values()):
        raise RuntimeError("Verificación de la federación de Zabbix incompleta.")
    return result


if __name__ == "__main__":
    print(json.dumps(instalar()))
