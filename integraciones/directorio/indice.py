"""Resolver paquetes Ubuntu de la copia. Se ejecuta sin red en el Linux de SOCL."""

import hashlib
import json
import os
import socket
import subprocess
import sys
import tempfile
from pathlib import Path

import apt
import apt_pkg

SIGNER = "F6ECB3762474EDA9D21B7022871920D1991BC93C"
TARGETS = (
    "samba-ad-dc",
    "samba-ad-provision",
    "samba-common-bin",
    "smbclient",
    "ldap-utils",
    "dnsutils",
    "openssl",
    "openjdk-21-jre-headless",
    "krb5-user",
    "python3",
)
INDEX = Path("/var/lib/apt/lists")


def check(value):
    if not value:
        raise ValueError("Lote Ubuntu sin verificar.")


def normalize(record):
    return {k: record[k] for k in ("Package", "Version", "Size", "Filename", "SHA256")}


def resolve(status):
    apt_pkg.config.set("Dir::State::status", str(status))
    apt_pkg.config.set("APT::Install-Recommends", "false")
    apt_pkg.config.set("APT::Install-Suggests", "false")
    apt_pkg.config.set("Debug::NoLocking", "true")
    apt_pkg.config.set("Dir::Cache::pkgcache", "")
    apt_pkg.config.set("Dir::Cache::srcpkgcache", "")
    with apt.Cache(memonly=True) as cache:
        for pkg in TARGETS:
            cache[pkg].mark_install()
        changed = cache.get_changes()
        check(not cache.broken_count and not any(x.marked_delete for x in changed))
        return {p.name: normalize(p.candidate.record) for p in changed}


def authenticated(packages, key):
    checked = {}
    date = {}
    for suite in ("noble", "noble-updates", "noble-security"):
        domain = "security" if suite == "noble-security" else "archive"
        prefix = f"{domain}.ubuntu.com_ubuntu_dists_{suite}_"
        release = INDEX / (prefix + "InRelease")
        proof = subprocess.run(
            ["gpgv", "--status-fd=1", "--keyring", key, release],
            capture_output=True,
            text=True,
            check=True,
            timeout=10,
        )
        check(("[GNUPG:] VALIDSIG " + SIGNER + " ") in proof.stdout)
        signed = release.read_text().splitlines()
        check("Origin: Ubuntu" in signed and "Suite: " + suite in signed)
        date[suite] = next(line[6:] for line in signed if line.startswith("Date: "))
        for section in ("main", "universe"):
            target = f"{section}/binary-amd64/Packages"
            path = INDEX / (prefix + target.replace("/", "_"))
            with path.open("rb") as f:
                digest = hashlib.file_digest(f, "sha256").hexdigest()
                check(
                    [digest, str(os.fstat(f.fileno()).st_size), target]
                    in [line.split() for line in signed if line.endswith(" " + target)]
                )
                f.seek(0)
                for record in apt_pkg.TagFile(f):
                    name = record["Package"]
                    if name in packages and normalize(record) == packages[name]:
                        checked[name] = packages[name]
    check(checked == packages)
    return dict(signing_key=SIGNER, release=date, packages=checked)


def main():
    check(
        socket.if_nameindex() == [(1, "lo")]
        and Path("/etc/socl/entorno").read_text().strip() == "SOCL-Lab-v1"
    )
    check(not any(Path("/mnt").glob("[a-z]/Repositorios")))
    with tempfile.TemporaryDirectory(prefix="socl-indice.", dir="/var/tmp") as tmp:
        key = Path(tmp) / "ubuntu.gpg"
        status = Path(tmp) / "status"
        stream = sys.stdin.buffer
        key.write_bytes(stream.read(int(stream.readline())))
        status.write_bytes(stream.read())
        packages = resolve(status)
        print(json.dumps(authenticated(packages, key), sort_keys=True))


if __name__ == "__main__":
    main()
