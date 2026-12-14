"""Inventario pasivo del laboratorio, sin sondear destinos de red."""

import hashlib
import importlib.metadata
import ipaddress
import json
import os
import platform
import subprocess
from datetime import UTC, datetime
from pathlib import Path
from tempfile import NamedTemporaryFile

from cryptography import x509

from integraciones import identidad
from integraciones.identidad import admin
from integraciones.laboratorio import linux
from integraciones.yamcs import servidor
from scripts.requisitos import checked_node

from . import custodia, java17, paquete

ROOT = custodia.ROOT
WINDOWS = {8765, 18081, 18082, 18090, 18443, 19082}
GUEST = {1514, 1515, 55000, 9200, 9300, 10050, 10051, 18081, 18443, 5432}
PRIVATE = {
    "mission",
    "escenarios/etapa4",
    "identidad",
    "etapa4",
    "etapa5",
    "custodia",
    "observacion/etapa4",
    "conectores/etapa4",
}
CERTS = [
    "/etc/wazuh-dashboard/certs/dashboard.pem",
    "/etc/wazuh-indexer/certs/indexer.pem",
    "/etc/wazuh-indexer/certs/root-ca.pem",
]
PACKAGES = "wazuh-dashboard wazuh-manager wazuh-indexer filebeat zabbix-agent zabbix-server-pgsql zabbix-frontend-php postgresql-16 php8.3-fpm nginx"


def local(address):
    if address == "*":
        return False
    ip = ipaddress.ip_address(address.strip("[]").split("%", 1)[0])
    if isinstance(ip, ipaddress.IPv6Address) and ip.ipv4_mapped:
        ip = ip.ipv4_mapped
    return ip.is_loopback


def bindings(rows, ports):
    result = []
    for line in rows.splitlines():
        address, port = line.split()[3].rsplit(":", 1)
        if port.isdecimal() and int(port) in ports:
            result.append(
                {"port": int(port), "bind": address if local(address) else "FUERA_DE_LOOPBACK"}
            )
    return sorted(result, key=lambda item: item["port"])


def _cert(data, now):
    cert = x509.load_pem_x509_certificate(data)
    days = (cert.not_valid_after_utc - now).days
    return {
        "vence": cert.not_valid_after_utc.date().isoformat(),
        "dias": days,
        "revisar": days < 45 or now < cert.not_valid_before_utc,
    }


def _host():
    script = r"""
$ErrorActionPreference='Stop'
$acl=@{}
foreach($d in @('mission','escenarios/etapa4','identidad','etapa4','etapa5','custodia','observacion/etapa4','conectores/etapa4')){
  $path=Join-Path '.local' $d
  if(Test-Path -LiteralPath $path){
    $a=Get-Acl -LiteralPath $path
    $broad=@($a.GetAccessRules($true,$true,[System.Security.Principal.SecurityIdentifier]) |
       Where-Object { $_.IdentityReference.Value -in @('S-1-1-0','S-1-5-32-545','S-1-5-11') -and $_.AccessControlType -eq 'Allow' })
    $acl[$d]=@{inherited=(-not $a.AreAccessRulesProtected);broad=$broad.Count}
  }
}
$binds=@(Get-NetTCPConnection -State Listen | Where-Object { $_.LocalPort -in @(8765,18081,18082,18090,18443,19082) } |
    Select-Object LocalAddress,LocalPort)
@{acls=$acl;binds=$binds} | ConvertTo-Json -Compress -Depth 4
"""
    data = json.loads(
        subprocess.check_output(
            ["powershell.exe", "-NoProfile", "-NonInteractive", "-Command", script],
            env={
                **os.environ,
                "PSModulePath": str(
                    Path(os.environ["SystemRoot"]) / "System32/WindowsPowerShell/v1.0/Modules"
                ),
            },
            cwd=ROOT,
            timeout=30,
        )
    )
    data["binds"] = bindings(
        "\n".join(f"LISTEN 0 0 {r['LocalAddress']}:{r['LocalPort']}" for r in data["binds"]),
        WINDOWS,
    )
    return data


def _library(path):
    with path.open("rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()


def collect():
    now = datetime.now(UTC)
    linux.check_guest()

    def guest(*args):
        return subprocess.check_output([*linux.WSL, *args], timeout=20)

    packages = guest("dpkg-query", "-W", *PACKAGES.split()).decode()
    linux_rows = guest("ss", "-Hlnt").decode()
    host = _host()
    ca = {Path(p).name: _cert(guest("cat", p), now) for p in CERTS}
    keys = admin.request("GET", "/keys")
    for key in keys["keys"]:
        if key.get("certificate") and key["kid"] == keys["active"].get("RS256"):
            ca["keycloak-rs256"] = _cert(
                (
                    "-----BEGIN CERTIFICATE-----\n"
                    + key["certificate"]
                    + "\n-----END CERTIFICATE-----"
                ).encode(),
                now,
            )
    realm = admin.request("GET", "")
    clients = admin.request("GET", "/clients")
    python = {dist.name: dist.version for dist in importlib.metadata.distributions()}
    npm = json.loads((ROOT / "package-lock.json").read_bytes())["packages"]
    versions = {k: v["version"] for k, v in npm.items() if k and "version" in v}
    libraries = {
        name: {p.name: _library(p) for p in path.glob("*.jar")}
        for name, path in (
            ("yamcs", servidor.BASE / "lib"),
            ("keycloak", identidad.KC / "lib/lib/main"),
        )
    }
    return {
        "utc": now.isoformat(timespec="seconds"),
        "host": host,
        "guest": bindings(linux_rows, GUEST),
        "linux": dict(row.split("\t", 1) for row in packages.splitlines()),
        "certificados": ca,
        "identidad": {
            k: realm[k]
            for k in (
                "browserFlow",
                "bruteForceProtected",
                "failureFactor",
                "accessTokenLifespan",
                "ssoSessionIdleTimeout",
                "ssoSessionMaxLifespan",
                "eventsEnabled",
                "adminEventsEnabled",
            )
        }
        | {"direct_grants": sum(bool(c.get("directAccessGrantsEnabled")) for c in clients)},
        "python": platform.python_version(),
        "dependencias": python,
        "node": subprocess.check_output([checked_node(), "-v"], timeout=8, text=True).strip(),
        "npm_lock": versions,
        "java_ingenieria": subprocess.check_output(
            [java17.java(), "-XX:-UsePerfData", "-version"],
            stderr=subprocess.STDOUT,
            timeout=12,
            text=True,
        ).splitlines()[0],
        "jars": libraries,
    }


def report():
    folder = custodia.private(paquete.BASE)
    data = collect()
    checks = {
        "binds": all(
            row["bind"] != "FUERA_DE_LOOPBACK" for row in data["guest"] + data["host"]["binds"]
        ),
        "puertos_host": {r["port"] for r in data["host"]["binds"]} == WINDOWS,
        "puertos_linux": {r["port"] for r in data["guest"]} == GUEST - {5432, 1515},
        "certificados": len(data["certificados"]) == 4
        and all(not c["revisar"] for c in data["certificados"].values()),
        "acl": set(data["host"]["acls"]) == PRIVATE
        and all(not a["inherited"] and not a["broad"] for a in data["host"]["acls"].values()),
        "mfa": data["identidad"]["browserFlow"] == "socl-mfa"
        and not data["identidad"]["direct_grants"],
    }
    data["comprobaciones"] = checks
    path = paquete.safe(folder / "inventario.json")
    with NamedTemporaryFile("w", dir=folder, delete=False, encoding="utf8") as f:
        json.dump(data, f, indent=2, ensure_ascii=False)
    Path(f.name).replace(path)
    print(path)
    print(json.dumps(checks))
    if not all(checks.values()):
        raise RuntimeError("Hay condiciones del perfil que requieren revisión.")
