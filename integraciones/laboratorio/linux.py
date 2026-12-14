"""Importación por usuario de un sistema WSL2 exclusivo. No usa la distribución predeterminada."""

import hashlib
import io
import os
import subprocess
import sys
import tarfile
from pathlib import Path
from tempfile import TemporaryDirectory

from socl.ubicacion import en_unidad_local

ROOT = Path(__file__).resolve().parents[2]
BASE = ROOT / ".local" / "etapa4"
DISTRO = "SOCL-Lab"
IMAGE = "ubuntu-24.04.5-wsl-amd64.wsl"
URL = f"https://releases.ubuntu.com/noble/{IMAGE}"
HASH = "bb415d824822c4b878125729af451a5d18fb13d1cf5cbed9a7393ad64ac6039e"
WSL = ["wsl.exe", "-d", DISTRO, "-u", "root", "--cd", "/", "--exec"]
MARKER = "/etc/socl/entorno"
CONF = b"""[boot]
systemd=true
[automount]
enabled=false
mountFsTab=false
[interop]
enabled=false
appendWindowsPath=false
[user]
default=root
"""
SETUP = """set -eu
test "$(cat /etc/socl/entorno)" = SOCL-Lab-v1
test "$(cat /proc/1/comm)" = systemd
if grep -Eq " /mnt/[a-z](/| )" /proc/self/mountinfo; then exit 40; fi
getent group socl-read >/dev/null || groupadd --system socl-read
id socl-export >/dev/null 2>&1 || useradd --system -g socl-read -M -s /usr/sbin/nologin socl-export
install -d -m 0750 -o socl-export -g socl-read /var/lib/socl/entrada
install -d -m 0755 /opt/socl
systemctl disable --now apt-daily.timer apt-daily-upgrade.timer 2>/dev/null || :
sed -i 's|http://|https://|g' /etc/apt/sources.list.d/ubuntu.sources
apt-get -o Acquire::Retries=3 -o Acquire::ForceIPv4=true -o APT::Update::Error-Mode=any update
"""


def paths():
    if not en_unidad_local(ROOT) or BASE.resolve() != BASE:
        raise ValueError("SOCL requiere una ruta del proyecto sin enlaces.")
    BASE.mkdir(exist_ok=True, parents=True)


def distros(running=False):
    command = ["wsl.exe", "--list", "--quiet"]
    if running:
        command.append("--running")
    result = subprocess.check_output(command, timeout=20)
    return result.decode("utf-16-le" if b"\0" in result else "utf-8-sig").strip("\ufeff").split()


def registered():
    """Leer sólo el nombre, el volumen y la versión registrados para SOCL-Lab."""
    import winreg

    try:
        key = winreg.OpenKey(
            winreg.HKEY_CURRENT_USER, r"Software\Microsoft\Windows\CurrentVersion\Lxss"
        )
    except FileNotFoundError:
        return []
    found = []
    with key:
        for index in range(winreg.QueryInfoKey(key)[0]):
            with winreg.OpenKey(key, winreg.EnumKey(key, index)) as record:
                try:
                    name = winreg.QueryValueEx(record, "DistributionName")[0]
                except FileNotFoundError:
                    continue
                if name.casefold() == DISTRO.casefold():
                    path = winreg.QueryValueEx(record, "BasePath")[0].removeprefix("\\\\?\\")
                    found.append((Path(path), winreg.QueryValueEx(record, "Version")[0]))
    return found


def check_guest():
    if DISTRO not in distros():
        raise ValueError("Falta el entorno SOCL-Lab.")
    subprocess.run([*WSL, "grep", "-qx", "SOCL-Lab-v1", MARKER], check=True, timeout=40)


def prepare(archive, output):
    with archive.open("rb") as src:
        if hashlib.file_digest(src, "sha256").hexdigest() != HASH:
            raise ValueError("La imagen Ubuntu no coincide con SHA-256.")
        src.seek(0)
        with tarfile.open(fileobj=src, mode="r|*") as incoming, tarfile.open(output, "w|") as out:
            for item in incoming:
                if item.name in (
                    "etc/wsl.conf",
                    "etc/wsl-distribution.conf",
                    "usr/sbin/policy-rc.d",
                ):
                    continue
                out.addfile(item, incoming.extractfile(item) if item.isfile() else None)
            for path, data, mode in [
                ("etc/wsl.conf", CONF, 0o644),
                ("usr/sbin/policy-rc.d", b"#!/bin/sh\nexit 101\n", 0o755),
                (MARKER[1:], b"SOCL-Lab-v1\n", 0o644),
            ]:
                entry = tarfile.TarInfo(path)
                entry.size = len(data)
                entry.mode = mode
                out.addfile(entry, io.BytesIO(data))


def install():
    paths()
    folder = BASE / "linux"
    # En un Windows recién preparado, listar distribuciones puede fallar si no hay ninguna.
    # El registro de este usuario permite distinguir una importación previa sin arrancarla.
    if not registered():
        if os.path.lexists(folder):
            raise FileExistsError("Revisá el directorio Linux anterior. Se conserva sin cambios.")
        archive = BASE / IMAGE
        if not archive.exists():
            with TemporaryDirectory(dir=BASE) as td:
                temp = Path(td) / IMAGE
                subprocess.run(
                    ["curl.exe", "-fsSL", "--proto", "=https", "--retry", "2", URL, "-o", temp],
                    check=True,
                )
                temp.rename(archive)
        with TemporaryDirectory(dir=BASE) as td:
            output = Path(td) / "guest.tar"
            prepare(archive, output)
            subprocess.run(
                ["wsl.exe", "--import", DISTRO, folder, output, "--version", "2"], check=True
            )
    disk = folder / "ext4.vhdx"
    if (
        registered() != [(folder, 2)]
        or not disk.is_file()
        or disk.resolve() != disk
        or disk.stat().st_nlink != 1
    ):
        raise ValueError(
            "El disco de SOCL-Lab debe estar en la unidad del proyecto dentro del laboratorio."
        )
    check_guest()
    subprocess.run([*WSL, "bash", "-ec", SETUP], check=True)


if __name__ == "__main__":
    if sys.argv[1:] != ["instalar"]:
        sys.exit("Uso: python -m integraciones.laboratorio.linux instalar")
    install()
