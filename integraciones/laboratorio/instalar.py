"""Preparar el buzón y los programas del huésped mediante entrada estándar por WSL."""

import io
import secrets
import subprocess
import tarfile

from .linux import BASE, ROOT, WSL, check_guest, paths

SERVICE = """[Unit]
Description=SOCL - estado de los servicios del laboratorio
After=network.target

[Service]
Type=simple
ExecStart=/usr/bin/python3 -B /opt/socl/estado_linux.py
WorkingDirectory=/opt/socl
RuntimeDirectory=socl-monitor
ProtectSystem=strict
ProtectHome=true
PrivateTmp=true
NoNewPrivileges=true
Restart=on-failure
RestartSec=5
"""
SETUP = """set -eu
test "$(cat /etc/socl/entorno)" = SOCL-Lab-v1
umask 077
key=$(mktemp /etc/socl/clave.XXXXXXXX)
trap 'rm -f -- "$key"' EXIT
cat > "$key"
test "$(stat -c %s "$key")" = 32
if test -e /etc/socl/export.key; then
    cmp -s "$key" /etc/socl/export.key || { echo 'Clave distinta. Se conserva la anterior.' >&2; exit 1; }
else
    install -o socl-export -m 0400 "$key" /etc/socl/export.key
fi
log=/var/lib/socl/entrada/wazuh.jsonl
test -e "$log" || install -o socl-export -g socl-read -m 0640 /dev/null "$log"
"""


def guest(*cmd, data=None):
    subprocess.run([*WSL, *cmd], input=data, check=True, timeout=35)


def deploy(component):
    paths()
    check_guest()
    if component not in ("wazuh", "zabbix", "laboratorio"):
        raise ValueError("Servicio no reconocido.")
    folder = ROOT / "integraciones" / component
    bridge = component == "laboratorio"
    package = io.BytesIO()
    with tarfile.open(fileobj=package, mode="w") as tar:
        for file in sorted(folder.iterdir()):
            if file.is_symlink() or not file.is_file():
                continue
            if bridge and file.name not in {"recibir.py", "estado_linux.py"}:
                continue
            if file.suffix not in (".py", ".xml", ".sh", ".jsonl", ".json"):
                continue
            data = file.read_bytes().replace(b"\r\n", b"\n")
            info = tarfile.TarInfo(file.name if bridge else component + "/" + file.name)
            info.mode = 0o755 if file.suffix == ".sh" else 0o644
            info.size = len(data)
            tar.addfile(info, io.BytesIO(data))
    guest("tar", "-xf", "-", "-C", "/opt/socl", data=package.getvalue())
    if bridge:
        key = BASE / "canal.key"
        if not key.exists():
            with key.open("xb") as f:
                f.write(secrets.token_bytes(32))
        if key.resolve() != key or key.stat().st_nlink != 1:
            raise ValueError("No se admite un enlace a la clave.")
        guest("bash", "-ec", SETUP, data=key.read_bytes())
        guest(
            "bash", "-ec", "cat > /etc/systemd/system/socl-monitor.service", data=SERVICE.encode()
        )
        guest("systemctl", "daemon-reload")
        guest("systemctl", "restart", "socl-monitor")
