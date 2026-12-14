"""SAML de Zabbix en SOCL-Lab, con aprovisionamiento JIT de un rol de consulta."""

import base64
import json
import os
import shutil
import subprocess
import sys
from pathlib import Path

from configurar import session

SP = "http://127.0.0.3:18081/index_sso.php"
IDP = "http://127.0.0.4:18082/realms/socl"
DIRECTORY = "SOCL Keycloak"
GROUP = "SOCL / Consulta SAML"
ROLE = "SOCL / Lectura SAML"
HOST_GROUP = "SOCL / Laboratorio"
MAPPING = "zabbix-lectura"
UI = {"monitoring.problems", "monitoring.hosts", "monitoring.latest_data"}
STORE = Path("/etc/zabbix/saml")
CONF = Path("/etc/zabbix/web/zabbix.conf.php")
INCLUDE = "if (is_readable('/etc/zabbix/saml/sso.php')) { require '/etc/zabbix/saml/sso.php'; }"
PHP = """<?php
$SSO['SP_KEY'] = '/etc/zabbix/saml/sp.key';
$SSO['SP_CERT'] = '/etc/zabbix/saml/sp.crt';
$SSO['IDP_CERT'] = '/etc/zabbix/saml/idp.crt';
$SSO['SETTINGS'] = [
    'baseurl' => 'http://127.0.0.3:18081/',
    'strict' => true,
    'security' => [
        'requestedAuthnContext' => false,
        'wantXMLValidation' => true,
        'relaxDestinationValidation' => false,
        'signatureAlgorithm' => 'http://www.w3.org/2001/04/xmldsig-more#rsa-sha256',
        'digestAlgorithm' => 'http://www.w3.org/2001/04/xmlenc#sha256'
    ]
];
"""


def openssl(*args, data=None):
    return subprocess.run(
        ["openssl", *args], input=data, capture_output=True, timeout=25, check=True
    ).stdout


def protect(file):
    shutil.chown(file, "root", "www-data")
    file.chmod(0o640)


def atomic(file, data):
    tmp = file.with_name("." + file.name + ".new")
    tmp.write_bytes(data)
    protect(tmp)
    tmp.replace(file)


def sp_certificate():
    STORE.mkdir(mode=0o750, exist_ok=True)
    shutil.chown(STORE, "root", "www-data")
    STORE.chmod(0o750)
    key, cert = STORE / "sp.key", STORE / "sp.crt"
    if not key.exists() and not cert.exists():
        openssl(
            "req",
            "-x509",
            "-newkey",
            "rsa:3072",
            "-nodes",
            "-days",
            "730",
            "-sha256",
            "-subj",
            "/CN=SOCL-Zabbix-SP",
            "-keyout",
            str(key),
            "-out",
            str(cert),
        )
    protect(key)
    protect(cert)
    openssl("x509", "-in", str(cert), "-checkend", "86400", "-noout")
    public = openssl("pkey", "-in", str(key), "-pubout")
    if public != openssl("x509", "-in", str(cert), "-pubkey", "-noout"):
        raise RuntimeError("El certificado del SP y su clave no coinciden.")
    raw = openssl("x509", "-in", str(cert), "-outform", "DER")
    return base64.b64encode(raw).decode("ascii")


def grant(api):
    hostid = api("hostgroup.get", filter={"name": [HOST_GROUP]})[0]["groupid"]
    groups = api("usergroup.get", filter={"name": [GROUP]})
    rights = [{"id": hostid, "permission": 2}]
    if groups:
        gid = groups[0]["usrgrpid"]
        api("usergroup.update", usrgrpid=gid, hostgroup_rights=rights, templategroup_rights=[])
    else:
        gid = api("usergroup.create", name=GROUP, hostgroup_rights=rights)["usrgrpids"][0]
    rules = {
        "ui.default_access": 0,
        "api.access": 0,
        "actions.default_access": 0,
        "modules.default_access": 0,
        "services.read.mode": 0,
        "services.write.mode": 0,
    }
    roles = api("role.get", filter={"name": [ROLE]})
    if roles:
        rid = roles[0]["roleid"]
    else:
        rid = api("role.create", name=ROLE, type=1, rules=rules)["roleids"][0]
    # En 7.0 los defaults sólo rigen para funciones nuevas. Enumerar las actuales.
    existing = api("role.get", roleids=[rid], selectRules="extend")[0]["rules"]
    for section in ("ui", "actions", "modules"):
        rules[section] = [
            dict(r, status=int(section == "ui" and r["name"] in UI)) for r in existing[section]
        ]
    api("role.update", roleid=rid, type=1, rules=rules)
    if not restricted(api):
        raise RuntimeError("No se pudo limitar el rol de consulta SAML.")
    return [{"name": MAPPING, "roleid": rid, "user_groups": [{"usrgrpid": gid}]}]


def restricted(api):
    roles = api("role.get", filter={"name": [ROLE]}, selectRules="extend")
    if len(roles) != 1 or roles[0]["type"] != "1":
        return False
    rules = roles[0]["rules"]
    return (
        all(
            rules[k] == "0"
            for k in (
                "api.access",
                "ui.default_access",
                "actions.default_access",
                "modules.default_access",
                "services.read.mode",
                "services.write.mode",
            )
        )
        and {r["name"] for r in rules["ui"] if r["status"] == "1"} == UI
        and all(r["status"] == "0" for r in rules["actions"] + rules["modules"])
    )


def mapped(api, row, disabled_id):
    roles = api("role.get", filter={"name": [ROLE]})
    groups = api(
        "usergroup.get",
        filter={"name": [GROUP]},
        selectHostGroupRights="extend",
        selectTemplateGroupRights="extend",
    )
    hosts = api("hostgroup.get", filter={"name": [HOST_GROUP]})
    disabled = api("usergroup.get", filter={"name": ["Disabled"], "users_status": 1})
    if not all(len(x) == 1 for x in (roles, groups, hosts, disabled)):
        return False
    group = groups[0]
    return (
        group["users_status"] == "0"
        and disabled[0]["usrgrpid"] == disabled_id
        and group["hostgroup_rights"] == [{"id": hosts[0]["groupid"], "permission": "2"}]
        and group["templategroup_rights"] == []
        and row.get("provision_status") == "1"
        and row.get("username_attribute") == "kc_id"
        and row.get("group_name") == "groups"
        and row.get("provision_groups")
        == [
            {
                "name": MAPPING,
                "roleid": roles[0]["roleid"],
                "user_groups": [{"usrgrpid": group["usrgrpid"]}],
            }
        ]
    )


def directories(api):
    rows = api("userdirectory.get", filter={"idp_type": 2}, selectProvisionGroups="extend")
    if rows and (len(rows) != 1 or rows[0]["name"] != DIRECTORY):
        raise RuntimeError("Existe un proveedor SAML ajeno al laboratorio.")
    return rows


def activate(api):
    rows = directories(api)
    config = dict(
        name=DIRECTORY,
        idp_type=2,
        idp_entityid=IDP,
        sp_entityid=SP,
        sso_url=IDP + "/protocol/saml",
        slo_url=IDP + "/protocol/saml",
        username_attribute="kc_id",
        group_name="groups",
        nameid_format="urn:oasis:names:tc:SAML:2.0:nameid-format:persistent",
        sign_messages=1,
        sign_assertions=1,
        sign_authn_requests=1,
        sign_logout_requests=1,
        sign_logout_responses=1,
        encrypt_assertions=1,
        provision_status=1,
        provision_groups=grant(api),
    )
    if rows:
        api("userdirectory.update", userdirectoryid=rows[0]["userdirectoryid"], **config)
    else:
        api("userdirectory.create", **config)
    disabled = api("usergroup.get", filter={"name": ["Disabled"], "users_status": 1})[0]["usrgrpid"]
    api(
        "authentication.update",
        saml_auth_enabled=1,
        saml_case_sensitive=1,
        saml_jit_status=1,
        disabled_usrgrpid=disabled,
    )


def install():
    sp_certificate()
    der = base64.b64decode(sys.stdin.buffer.read(24000), validate=True)
    openssl("x509", "-inform", "DER", "-checkend", "86400", "-noout", data=der)
    pem = openssl("x509", "-inform", "DER", "-outform", "PEM", data=der)
    with session() as api:
        directories(api)
        atomic(STORE / "idp.crt", pem)
        atomic(STORE / "sso.php", PHP.encode())
        if INCLUDE not in CONF.read_text():
            atomic(CONF, CONF.read_bytes() + b"\n" + INCLUDE.encode() + b"\n")
        subprocess.run(["php", "-l", str(CONF)], capture_output=True, check=True)
        subprocess.run(["php", "-l", str(STORE / "sso.php")], capture_output=True, check=True)
        activate(api)


def status():
    with session() as api:
        auth = api(
            "authentication.get",
            output=[
                "saml_auth_enabled",
                "saml_jit_status",
                "saml_case_sensitive",
                "authentication_type",
                "disabled_usrgrpid",
            ],
        )
        rows = directories(api)
        row = rows[0] if rows else {}
        flags = [
            "sign_messages",
            "sign_assertions",
            "sign_authn_requests",
            "sign_logout_requests",
            "sign_logout_responses",
            "encrypt_assertions",
        ]
        return {
            "saml": all(
                auth.get(k) == "1"
                for k in ("saml_auth_enabled", "saml_jit_status", "saml_case_sensitive")
            ),
            "idp": row.get("idp_entityid") == IDP,
            "sp": row.get("sp_entityid") == SP,
            "signed_and_encrypted": all(row.get(k) == "1" for k in flags),
            "group_mapping": mapped(api, row, auth["disabled_usrgrpid"]),
            "read_only": restricted(api),
            "local_access": auth.get("authentication_type") == "0",
        }


if __name__ == "__main__":
    os.umask(0o077)
    if os.geteuid() or Path("/etc/socl/entorno").read_text().strip() != "SOCL-Lab-v1":
        sys.exit("Se requiere el laboratorio aislado SOCL-Lab.")
    action = sys.argv[1]
    if action == "certificado":
        print(sp_certificate())
    elif action in ("activar", "estado"):
        if action == "activar":
            install()
        print(json.dumps(status()))
    else:
        sys.exit("Acción SAML desconocida.")
