"""Comprobaciones locales y preparación explícita de WSL. Sin instalaciones al importar."""

import json
import os
import re
import socket
import subprocess
from pathlib import Path

SYSTEM = Path(os.environ.get("SystemRoot", r"C:\Windows")) / "System32"
PS = SYSTEM / "WindowsPowerShell/v1.0/powershell.exe"
WSL = SYSTEM / "wsl.exe"
PUERTOS = {
    ("127.0.0.1", 8765): "Meridiano",
    ("127.0.0.2", 18090): "Yamcs",
    ("127.0.0.4", 18082): "Keycloak",
    ("127.0.0.4", 19082): "salud de Keycloak",
    ("127.0.0.1", 18081): "Zabbix",
    ("127.0.0.3", 18081): "acceso a Zabbix",
    ("127.0.0.1", 18443): "Wazuh",
}
CONSULTA = """
$ErrorActionPreference = 'Stop'
$f = Get-CimInstance Win32_OptionalFeature -Filter "Name = 'VirtualMachinePlatform'"
$p = Get-CimInstance Win32_Processor | Select-Object -First 1
$h = (Get-CimInstance Win32_ComputerSystem).HypervisorPresent
@{vmp=($f.InstallState -eq 1); vm=[bool]$p.VirtualizationFirmwareEnabled; hypervisor=[bool]$h} | ConvertTo-Json -Compress
"""
# El único proceso elevado es la herramienta de Windows con argumentos fijos.
INSTALAR = r"""
$ErrorActionPreference = 'Stop'
$exe = Join-Path $env:SystemRoot 'System32\wsl.exe'
if ((Get-AuthenticodeSignature -LiteralPath $exe).Status -ne 'Valid') {exit 5}
$p = Start-Process -FilePath $exe -ArgumentList '--install','--no-distribution' -WorkingDirectory "$env:SystemRoot\System32" -Verb RunAs -WindowStyle Hidden -Wait -PassThru
exit $p.ExitCode
"""


class Pausa(RuntimeError):
    """Descripción para la persona a cargo, sin datos internos de las herramientas."""


def powershell(source, timeout):
    return subprocess.run(
        [PS, "-NoProfile", "-NonInteractive", "-Command", source],
        cwd=SYSTEM,
        capture_output=True,
        stdin=subprocess.DEVNULL,
        timeout=timeout,
        creationflags=subprocess.CREATE_NO_WINDOW,
    )


def plataforma():
    try:
        estado = powershell(CONSULTA, 45)
        if estado.returncode:
            raise ValueError
        datos = json.loads(estado.stdout)
        if any(type(datos[k]) is not bool for k in ("vmp", "vm", "hypervisor")):
            raise ValueError
        return datos
    except (OSError, KeyError, ValueError, TypeError, subprocess.SubprocessError):
        raise Pausa(
            "Windows no pudo informar la virtualización. Revisá el acceso a la administración local de Windows y reintentá."
        ) from None


def wsl_version():
    if not WSL.is_file():
        return None
    try:
        result = subprocess.run(
            [WSL, "--version"],
            cwd=SYSTEM,
            stdin=subprocess.DEVNULL,
            capture_output=True,
            timeout=25,
            creationflags=subprocess.CREATE_NO_WINDOW,
        )
        if not result.returncode:
            raw = result.stdout
            data = raw.decode("utf-16-le" if b"\0" in raw else "utf-8-sig", errors="replace")
            first = next((s for s in data.splitlines() if s.strip()), "")
            version = re.search(r"\b(\d+\.\d+\.\d+(?:\.\d+)?)\b", first)
            if version:
                return version[1]
    except (OSError, subprocess.SubprocessError):
        pass
    return None


def conflictos():
    ocupados = []
    for address, servicio in PUERTOS.items():
        with socket.socket() as sock:
            try:
                sock.setsockopt(socket.SOL_SOCKET, socket.SO_EXCLUSIVEADDRUSE, 1)
                sock.bind(address)
            except OSError:
                ocupados.append(f"{servicio} ({address[1]})")
    return ocupados


def requisitos(datos, retomar):
    equipo = datos["equipo"]
    if not datos["academia"] or not datos["entorno"] or not datos["esencial"]:
        raise Pausa("Falta Essential. Abrí Asistente.cmd y volvé a seleccionar el perfil.")
    if equipo["windows_build"] < 19041 or not datos["python_x64"]:
        raise Pausa("Se necesita Windows x64 con compatibilidad para WSL 2.")
    if not retomar:
        if (equipo["ram_libre_gib"] or 0) < 8:
            raise Pausa(
                "Se necesitan al menos 8 GiB de memoria disponible. Cerrá las aplicaciones que no estés usando y reintentá."
            )
        if equipo["disco_libre_gib"] < 12:
            raise Pausa(
                "Liberá espacio en la unidad de SOC-L. La copia necesita 12 GiB libres después de instalar los servicios."
            )
        ocupados = conflictos()
        if ocupados:
            raise Pausa(
                "Puertos ocupados o reservados para "
                + ", ".join(ocupados)
                + ". Cerrá sólo sesiones propias o usá un equipo libre."
            )


def preparar_wsl(notificar, confirmar):
    notificar("Verificando virtualización y WSL 2…")
    p = plataforma()
    if not (p["vm"] or p["hypervisor"]):
        raise Pausa(
            "Windows no detecta virtualización. En una máquina virtual habilitá la virtualización anidada antes de continuar."
        )
    if not WSL.is_file():
        raise Pausa(
            "No se encontró el componente wsl.exe de Windows. Revisá las actualizaciones y la edición del sistema."
        )
    version = wsl_version() if p["vmp"] else None
    if not p["vmp"] or not version:
        if not confirmar():
            raise Pausa(
                "WSL pendiente. No se solicitó elevación. Podés reanudar desde Asistente.cmd."
            )
        notificar(
            "Esperando la autorización de Windows para instalar WSL sin Ubuntu predeterminado…"
        )
        try:
            code = powershell(INSTALAR, 1800).returncode
        except (OSError, subprocess.SubprocessError):
            raise Pausa(
                "No se confirmó el fin de la instalación de WSL. Esperá a que Windows termine antes de reintentar."
            ) from None
        if code not in (0, 3010):
            raise Pausa(
                "Windows no completó la preparación de WSL. Comprobá el permiso administrativo, la conectividad y las actualizaciones del sistema."
            )
        raise Pausa(
            "Guardá tu trabajo y reiniciá Windows. Después abrí Asistente.cmd en la misma carpeta y elegí el mismo perfil. El asistente no reinicia el equipo."
        )
    if not p["hypervisor"]:
        raise Pausa(
            "La plataforma de virtualización aún no se inició. Reiniciá Windows o revisá la virtualización anidada de la máquina."
        )
    if tuple(map(int, version.split(".")[:3])) < (0, 67, 6):
        raise Pausa("La versión de WSL no admite systemd. Actualizá WSL desde Windows y reintentá.")
    notificar(f"WSL {version} detectado. Se verificará systemd dentro de SOCL-Lab.")
