"""Comprobación con Python estándar, sin consultar credenciales, red ni servicios WSL."""

import argparse
import ctypes
import json
import os
import re
import shutil
import subprocess
import sys
import sysconfig
import tempfile
import textwrap
from pathlib import Path

ROOT = Path(__file__).absolute().parents[1]
LOCAL = ROOT / ".local"
PYTHON = ROOT / ".venv/Scripts/python.exe"
PYTHON_MIN = (3, 12, 16)
NODE_MIN = (26, 15, 0)
ACADEMY = (
    "scripts/motores.cmd",
    "SOC-L.cmd",
    "scripts/SOCL.cmd",
    "scripts/entorno.cmd",
    "socl/campus/inicio.py",
    "socl/campus/web/inicio.html",
    "socl/campus/web/inicio.js",
    "socl/campus/web/inicio.css",
    "socl/campus/web/academia.js",
    "docs/etapa9/guia.md",
)
ESSENTIAL = (
    "openmct/dist/openmct.js",
    "openmct/dist/espressoTheme.css",
    "world-atlas/countries-110m.json",
    "topojson-client/dist/topojson-client.min.js",
    "lucide/dist/umd/lucide.min.js",
    "@fontsource-variable/inter/files/inter-latin-wght-normal.woff2",
    "@fontsource/ibm-plex-mono/files/ibm-plex-mono-latin-500-normal.woff2",
)
PROFESSIONAL = {
    "Java de ingeniería": "etapa5/ingenieria/jdk-17.0.21.1+2-jre/bin/java.exe",
    "Yamcs": "etapa4/yamcs/instalado.json",
    "Linux exclusivo": "etapa4/linux/ext4.vhdx",
    "Keycloak": "identidad/keycloak-26.8.2/lib/quarkus-run.jar",
    "Copia de aula": "etapa5/copias/cierre-01/centro.aes",
    "Cliente Hub": "campus/acceso/cliente.dpapi",
    "Cliente Yamcs": "etapa7/yamcs-campus/cliente.dpapi",
}


class Memory(ctypes.Structure):
    _fields_ = [("size", ctypes.c_uint32), ("load", ctypes.c_uint32)] + [
        (field, ctypes.c_uint64)
        for field in ("total", "free", "page", "left", "space", "unused", "ext")
    ]


def version(args):
    try:
        result = subprocess.run(
            args, cwd=ROOT, stdin=subprocess.DEVNULL, capture_output=True, timeout=12, check=True
        )
        match = re.fullmatch(rb"v?(\d+\.\d+(?:\.\d+)?)", result.stdout.strip())
        return match[1].decode("ascii") if match else None
    except (OSError, subprocess.SubprocessError):
        return None


def available(path):
    return path.is_file() and path.resolve() == path


def writable():
    if (
        os.name != "nt"
        or len(ROOT.drive) != 2
        or ctypes.windll.kernel32.GetDriveTypeW(ROOT.anchor) != 3
        or any(
            p.resolve() != p
            for p in (
                ROOT,
                LOCAL,
                LOCAL / "tmp",
                LOCAL / "profile",
                LOCAL / "npm",
                LOCAL / "pip",
                ROOT / ".venv",
                ROOT / "node_modules",
                PYTHON,
            )
        )
    ):
        return False
    try:
        with tempfile.TemporaryFile(dir=ROOT):
            return True
    except OSError:
        return False


def platform():
    memory = Memory()
    memory.size = ctypes.sizeof(memory)
    kernel = ctypes.windll.kernel32
    measured = kernel.GlobalMemoryStatusEx(ctypes.byref(memory))
    return {
        "windows_build": sys.getwindowsversion().build,
        "cpu_logicas": os.cpu_count(),
        "ram_gib": round(memory.total / 2**30, 1) if measured else None,
        "ram_libre_gib": round(memory.free / 2**30, 1) if measured else None,
        "disco_libre_gib": round(shutil.disk_usage(ROOT).free / 2**30, 1),
        "virtualizacion_indicada": bool(kernel.IsProcessorFeaturePresent(21)),
        "wsl_ejecutable": bool(shutil.which("wsl.exe")),
    }


def compatible(number, minimum, branch):
    if not isinstance(number, str) or not re.fullmatch(r"[0-9]{1,3}(?:\.[0-9]{1,3}){2}", number):
        return False
    current = tuple(map(int, number.split(".")))
    return current[:branch] == minimum[:branch] and current >= minimum


def python_ok():
    return (
        sys.implementation.name == "cpython"
        and sys.version_info.releaselevel == "final"
        and compatible(".".join(map(str, sys.version_info[:3])), PYTHON_MIN, 2)
        and sysconfig.get_platform() == "win-amd64"
    )


def venv_ok():
    # No cargar site ni paquetes de un entorno heredado antes de comprobar su motor.
    return (
        available(ROOT / ".venv/pyvenv.cfg")
        and available(PYTHON)
        and compatible(
            version(
                [
                    str(PYTHON),
                    "-I",
                    "-B",
                    "-S",
                    "-c",
                    "import sys,sysconfig; v=sys.version_info; "
                    "print('.'.join(map(str,v[:3])) if sys.implementation.name=='cpython' and "
                    "v.releaselevel=='final' and sysconfig.get_platform()=='win-amd64' else 'incompatible')",
                ]
            ),
            PYTHON_MIN,
            2,
        )
    )


def environment_exists():
    return (ROOT / ".venv").exists()


def preflight():
    if not python_ok():
        print("Se requiere CPython 3.12 x64 desde 3.12.16. Abrí Preparar.cmd.")
        return False
    if environment_exists() and not venv_ok():
        print("Entorno .venv antiguo o incompleto. Conservá la carpeta y usá una extracción nueva.")
        return False
    return True


def tool(name):
    # Evitar que un ejecutable suelto en la carpeta de fuentes oculte al del sistema.
    portable = LOCAL / "herramientas/node" / name
    if portable.parent.exists():
        return str(portable) if available(portable) else None
    exe = shutil.which(name)
    if not exe or Path(exe).resolve().parent == ROOT:
        return None
    return str(Path(exe).resolve())


def node_version(node):
    if not node:
        return None
    return version([node, "-p", 'process.arch==="x64" ? process.versions.node : "incompatible"'])


def checked_node():
    node = tool("node.exe")
    if not compatible(node_version(node), NODE_MIN, 1):
        raise ValueError(
            "Se requiere Node.js 26 x64 desde 26.15.0. Abrí Preparar.cmd y elegí Essential."
        )
    return node


def npm_cli(node):
    # Usar el CLI de esta misma distribución, nunca un npm.cmd resuelto por separado.
    return Path(node).parent / "node_modules/npm/bin/npm-cli.js"


def npm_version(node):
    if not node:
        return None
    cli = npm_cli(node)
    if available(cli) and available(cli.parent.parent / "package.json"):
        try:
            v = json.loads((cli.parent.parent / "package.json").read_text("utf8")).get("version")
            if isinstance(v, str) and re.fullmatch(r"[0-9]+\.[0-9]+\.[0-9]+", v):
                return v
        except (OSError, ValueError, AttributeError):
            pass
    return None


def inspect():
    if os.name != "nt":
        raise OSError("Windows requerido")
    here = writable()
    files = all(available(ROOT / p) for p in ACADEMY)
    python = python_ok()
    try:
        import tkinter

        tk = tkinter.TkVersion
    except (ImportError, OSError):
        tk = None
    existing = environment_exists()
    safe_env = here and venv_ok()
    academy = bool(here and files and python and (not existing or safe_env))
    # -I no deshabilita site. No cargar pip desde un entorno rechazado.
    pip = None
    if academy:
        pip = version(
            [
                sys.executable,
                "-I",
                "-B",
                "-c",
                "from importlib.metadata import version;print(version('pip'))",
            ]
        )
    node = tool("node.exe")
    node_ver = node_version(node)
    node_ok = compatible(node_ver, NODE_MIN, 1)
    npm_ver = npm_version(node)
    prepared = bool(pip and tuple(map(int, pip.split(".")[:2])) >= (22, 3))
    installer = all(
        available(ROOT / p)
        for p in (
            "Instalar.cmd",
            "scripts/instalador.py",
            "requirements.txt",
            "package.json",
            "package-lock.json",
        )
    )
    assets = all(available(ROOT / "node_modules" / key) for key in ESSENTIAL)
    env_ok = bool(
        academy
        and safe_env
        and version(
            [
                str(PYTHON),
                "-I",
                "-B",
                "-c",
                "import sys,flask,waitress,skyfield,sgp4,argon2,cryptography,jwt; "
                "from pathlib import Path; import skyfield_data; "
                "ok=Path(sys.prefix).resolve()==(Path.cwd()/'.venv').resolve() and "
                "(Path(skyfield_data.__file__).parent/'data/de421.bsp').is_file(); "
                "print('1.0' if ok else 'incompleto')",
            ]
        )
    )
    return {
        "academia": academy,
        "instalar": bool(academy and installer and prepared and tk and node_ok and npm_ver),
        "esencial": bool(academy and tk and env_ok and assets),
        "equipo": platform(),
        "carpeta": here,
        "fuentes": files,
        "python": ".".join(map(str, sys.version_info[:3])),
        "python_x64": python,
        "tk": tk,
        "pip": pip,
        "pip_compatible": prepared,
        "node": node_ver,
        "npm": npm_ver,
        "node_compatible": node_ok,
        "entorno_antiguo": existing and not safe_env,
        "instalador": installer,
        "entorno": env_ok,
        "recursos_web": assets,
        "archivos_profesionales": {
            n: here and available(LOCAL / p) for n, p in PROFESSIONAL.items()
        },
    }


def explain(info):
    facts = info["equipo"]
    lines = [
        "SOC-L   /   Comprobación local",
        "",
        f"Windows {facts['windows_build']}  |  {facts['cpu_logicas']} CPU lógicas",
        f"RAM libre {facts['ram_libre_gib']} de {facts['ram_gib']} GiB  |  Disco libre {facts['disco_libre_gib']} GiB",
        "",
        "01  Academia    " + ("LISTA" if info["academia"] else "REVISAR"),
    ]
    if not info["carpeta"]:
        lines.append("    Extraé en una carpeta local nueva, con escritura y sin enlaces.")
    if not info["fuentes"] or not info["instalador"]:
        lines.append("    Faltan fuentes. Volvé a extraer el paquete completo.")
    if not info["python_x64"]:
        lines.append("    Se requiere CPython 3.12 x64 desde 3.12.16. Abrí Preparar.cmd.")
    else:
        lines.append(f"    Python {info['python']} x64 y un navegador para estudiar.")
    if info["academia"]:
        lines.append("    Abrí SOC-L.cmd y elegí Academia.")
    lines.extend(
        ["", "02  Instalación de Essential    " + ("PREPARADA" if info["instalar"] else "REVISAR")]
    )
    lines.append(
        "    "
        + "  |  ".join(
            f"{n} {info[k] or 'ausente'}"
            for n, k in (("pip", "pip"), ("Node.js", "node"), ("npm", "npm"))
        )
    )
    if not info["pip_compatible"]:
        lines.append("    Prepará pip 22.3 o superior para Python 3.12.")
    if not info["npm"] or not info["node_compatible"]:
        lines.append(
            "    Se necesita Node.js 26 x64 desde 26.15.0 con npm. Abrí Preparar.cmd y elegí Essential."
        )
    if info["entorno_antiguo"]:
        lines.append(
            "    .venv antiguo o incompleto. Conservá la carpeta y usá una extracción nueva."
        )
    if not info["tk"]:
        lines.append("    Falta Tcl/Tk para iniciar Essential y Mantenimiento. Abrí Preparar.cmd.")
    lines.extend(["", "03  Essential    " + ("INSTALADO" if info["esencial"] else "PENDIENTE")])
    if info["esencial"]:
        lines.append("    SOC-L.cmd > Entrenamiento > Essential > Primera observación.")
    elif info["instalar"]:
        lines.append("    Ejecutá Instalar.cmd y repetí Comprobar.cmd.")
    if not info["entorno"]:
        lines.append("    Pendiente el entorno Python de misión.")
    if not info["recursos_web"]:
        lines.append("    Pendientes Open MCT o recursos web.")
    lines.extend(["", "04  Operations y Cyber Range    OPCIONALES"])
    missing = [n for n, present in info["archivos_profesionales"].items() if not present]
    lines.append(
        "    "
        + ("WSL detectado" if facts["wsl_ejecutable"] else "Falta WSL")
        + "  |  Virtualización "
        + ("indicada" if facts["virtualizacion_indicada"] else "por confirmar")
    )
    if missing:
        lines.extend(
            textwrap.wrap(
                "Pendiente verificar " + ", ".join(missing) + ".",
                width=76,
                initial_indent="    ",
                subsequent_indent="    ",
            )
        )
    else:
        lines.append("    Archivos presentes. Falta comprobar los servicios en ejecución.")
    lines.append("    Esta comprobación no inicia servicios ni consulta contraseñas.")
    lines.extend(["", r"Guía y diagnóstico   docs\publicacion\instalacion.md"])
    return "\n".join(lines)


def main():
    if sys.argv[1:] == ["--arranque"]:
        return 0 if preflight() else 1
    if sys.argv[1:] == ["--node"]:
        try:
            checked_node()
            return 0
        except ValueError as error:
            print(error)
            return 1
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "nivel",
        choices=["resumen", "academia", "instalar", "esencial"],
        default="resumen",
        nargs="?",
    )
    parser.add_argument("--json", action="store_true")
    opts = parser.parse_args()
    try:
        info = inspect()
    except (OSError, RuntimeError, ValueError):
        print(
            "Comprobación incompleta. Revisá la carpeta y los permisos. Consultá docs/publicacion/instalacion.md."
        )
        return 2
    print(json.dumps(info, ensure_ascii=True) if opts.json else explain(info))
    return 0 if info["academia" if opts.nivel == "resumen" else opts.nivel] else 1


if __name__ == "__main__":
    sys.exit(main())
