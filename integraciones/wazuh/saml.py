"""Federación opcional de Wazuh 4.14.11. Se ejecuta únicamente en SOCL-Lab."""

import base64
import contextlib
import http.client
import json
import os
import secrets
import subprocess
import sys
import time
from pathlib import Path

from configurar import DASH, OPEN, REPO, SECRETO, escribir, leer
from control import estado, local

IDP = "http://127.0.0.4:18082/realms/socl"
ISSUER = "socl-wazuh"
GROUP = "wazuh-lectura"
DASHBOARD = "https://localhost:18443"
SECURITY = OPEN / "opensearch-security"
CONFIG = SECURITY / "config.yml"
ROLES = SECURITY / "roles_mapping.yml"
VISOR = DASH / "opensearch_dashboards.yml"
META = SECURITY / "socl-idp.xml"
DOMAIN = "socl_saml_domain"
PRIVATE = OPEN / "certs/socl-saml-key.pem"
PUBLIC = SECRETO / "socl-saml.pem"
BACKUP = SECRETO / "antes-de-saml"
FILES = {CONFIG: "wazuh-indexer", ROLES: "wazuh-indexer", VISOR: "wazuh-dashboard"}


def command(*args, timeout=60, data=None, env=None):
    return subprocess.run(
        args, check=True, timeout=timeout, capture_output=True, input=data, env=env
    ).stdout


def certificate():
    if PUBLIC.exists() != PRIVATE.exists():
        raise RuntimeError("Par SAML incompleto. Restaurar el par íntegro.")
    if not PUBLIC.exists():
        key = SECRETO / "socl-saml-key.pem"
        command(
            "openssl",
            "req",
            "-x509",
            "-newkey",
            "rsa:3072",
            "-nodes",
            "-keyout",
            key,
            "-out",
            PUBLIC,
            "-days",
            "825",
            "-subj",
            "/O=SOCL/CN=socl-wazuh",
        )
        escribir(PRIVATE, key, "wazuh-indexer")
    body = command("openssl", "x509", "-in", PUBLIC, "-outform", "DER")
    return base64.b64encode(body).decode()


def metadata(value):
    data = base64.b64decode(value, validate=True)
    if not 256 <= len(data) <= 16384:
        raise ValueError("Tamaño inesperado de certificado.")
    command("openssl", "x509", "-inform", "DER", "-noout", "-checkend", "0", data=data)
    return f"""<EntityDescriptor xmlns="urn:oasis:names:tc:SAML:2.0:metadata" entityID="{IDP}">
  <IDPSSODescriptor WantAuthnRequestsSigned="true" protocolSupportEnumeration="urn:oasis:names:tc:SAML:2.0:protocol">
    <KeyDescriptor use="signing">
      <KeyInfo xmlns="http://www.w3.org/2000/09/xmldsig#">
        <X509Data><X509Certificate>{value}</X509Certificate></X509Data>
      </KeyInfo>
    </KeyDescriptor>
    <SingleLogoutService Binding="urn:oasis:names:tc:SAML:2.0:bindings:HTTP-Redirect" Location="{IDP}/protocol/saml"/>
    <NameIDFormat>urn:oasis:names:tc:SAML:2.0:nameid-format:persistent</NameIDFormat>
    <SingleSignOnService Binding="urn:oasis:names:tc:SAML:2.0:bindings:HTTP-Redirect" Location="{IDP}/protocol/saml"/>
  </IDPSSODescriptor>
</EntityDescriptor>
"""


def configure(cert):
    escribir(META, metadata(cert), "wazuh-indexer")
    cfg = leer(CONFIG)
    domains = cfg["config"]["dynamic"]["authc"]
    basic = domains["basic_internal_auth_domain"]
    if not basic["http_enabled"]:
        raise RuntimeError("El laboratorio requiere autenticación local activa.")
    basic.update(order=0)
    basic["http_authenticator"]["challenge"] = False
    key = SECRETO / "saml-exchange"
    if not key.exists():
        escribir(key, secrets.token_hex(64))
    domains[DOMAIN] = {
        "http_enabled": True,
        "transport_enabled": False,
        "order": 1,
        "http_authenticator": {
            "type": "saml",
            "challenge": True,
            "config": {
                "idp": {"metadata_file": str(META), "entity_id": IDP},
                "sp": {
                    "entity_id": ISSUER,
                    "signature_private_key_filepath": str(PRIVATE.relative_to(OPEN)),
                },
                "kibana_url": DASHBOARD,
                "roles_key": "Roles",
                "exchange_key": key.read_text(),
            },
        },
        "authentication_backend": {"type": "noop"},
    }
    maps = leer(ROLES)
    if maps["socl_lector"].get("users") != ["socl_lector"]:
        raise RuntimeError("Se requiere la asignación de lectura local del laboratorio.")
    maps["socl_lector"]["backend_roles"] = [GROUP]
    dashboard = leer(VISOR)
    dashboard.update(
        {
            "opensearch_security.auth.multiple_auth_enabled": True,
            "opensearch_security.auth.type": ["basicauth", "saml"],
            "opensearch_security.ui.saml.login.buttonname": "Ingresar con Keycloak",
            "opensearch_security.cookie.isSameSite": "None",
            "server.xsrf.allowlist": [
                "/_opendistro/_security/saml/acs",
                "/_opendistro/_security/saml/logout",
            ],
        }
    )
    for path, content in ((CONFIG, cfg), (ROLES, maps), (VISOR, dashboard)):
        escribir(path, content, FILES[path])


def apply():
    root = "/usr/share/wazuh-indexer"
    tool = root + "/plugins/opensearch-security/tools/securityadmin.sh"
    env = dict(os.environ, JAVA_HOME=root + "/jdk", OPENSEARCH_CONF_DIR=str(OPEN))
    # Actualización parcial. No cambia los usuarios ni las claves del índice.
    for path, section in ((ROLES, "rolesmapping"), (CONFIG, "config")):
        command(
            "bash",
            tool,
            "-f",
            path,
            "-t",
            section,
            "-icl",
            "-h",
            "127.0.0.1",
            "-p",
            "9200",
            "-cacert",
            SECRETO / "root-ca.pem",
            "-cert",
            SECRETO / "admin.pem",
            "-key",
            SECRETO / "admin-key.pem",
            env=env,
        )
    command("systemctl", "restart", "wazuh-dashboard")
    for _ in range(55):
        with contextlib.suppress(OSError, RuntimeError, http.client.HTTPException):
            if estado()["connected"]:
                local("/api/status", puerto=18443)
                return
        time.sleep(1)
    raise RuntimeError("El visor no confirmó su acceso local.")


def restore():
    if not all((BACKUP / p.name).is_file() for p in FILES):
        raise RuntimeError("No hay copia anterior a SAML.")
    for path, group in FILES.items():
        escribir(path, BACKUP / path.name, group)
    apply()


def activate(cert):
    if not estado()["connected"]:
        raise RuntimeError("Iniciá Wazuh antes de activar la federación.")
    before = {p: p.read_text() for p in FILES}
    if META.exists():
        before[META] = META.read_text()
    if DOMAIN not in leer(CONFIG)["config"]["dynamic"]["authc"]:
        BACKUP.mkdir(exist_ok=True, mode=0o700)
        for path in FILES:
            escribir(BACKUP / path.name, before[path])
    try:
        configure(cert)
        command("systemctl", "stop", "wazuh-manager")
        try:
            command("/var/ossec/framework/python/bin/python3", "-B", REPO / "rbac.py", "--saml")
        finally:
            command("systemctl", "start", "wazuh-manager")
        apply()
    except BaseException:
        for path, contents in before.items():
            escribir(path, contents, FILES.get(path, "wazuh-indexer"))
        apply()
        raise
    return {"dual": True, "local": True, "lectura": True}


if __name__ == "__main__":
    if os.geteuid() != 0 or Path("/etc/socl/entorno").read_text().strip() != "SOCL-Lab-v1":
        raise SystemExit("Entorno incorrecto.")
    os.umask(0o077)
    if sys.argv[1:] == ["certificado"]:
        print(certificate())
    elif sys.argv[1:] == ["activar"]:
        print(json.dumps(activate(sys.stdin.buffer.read(24000).decode("ascii").strip())))
    elif sys.argv[1:] == ["local"]:
        restore()
    else:
        raise SystemExit(2)
