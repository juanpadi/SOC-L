"""Pasos del instalador Essential. La salida de terceros nunca se publica en pantalla."""

import os
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
VENV = ROOT / ".venv/Scripts/python.exe"


if __package__:
    from . import requisitos
else:
    # El arranque aislado (-I -S) no agrega ni el proyecto ni el directorio del script.
    sys.path.insert(0, str(ROOT / "scripts"))
    import requisitos


def steps(node):
    python = [sys.executable, "-I", "-B"]
    pip = [*python, "-m", "pip", "--python", str(VENV)]
    return (
        (
            "Preparar el entorno Python local",
            [*python, "-m", "venv", "--without-pip", ".venv"] if not VENV.is_file() else None,
        ),
        (
            "Instalar paquetes Python con huellas SHA-256",
            [
                *pip,
                "install",
                "--only-binary=:all:",
                "--no-compile",
                "--require-hashes",
                "-r",
                "requirements.txt",
            ],
        ),
        ("Comprobar las dependencias de Python", [*pip, "check"]),
        (
            "Preparar Open MCT, mapas y recursos con npm",
            [
                node,
                str(requisitos.npm_cli(node)),
                "ci",
                "--ignore-scripts",
                "--no-audit",
                "--no-fund",
                "--include=dev",
            ],
        ),
        (
            "Verificar Essential en esta carpeta",
            [*python, "-S", "-X", "utf8", "scripts/requisitos.py", "esencial"],
        ),
    )


def diagnosis(output):
    data = output.lower()
    for markers, text in (
        (
            (b"eintegrity", b"do not match the hashes", b"hash mismatch"),
            "La huella no coincide. Detenete y verificá las fuentes y la caché. No desactives el control.",
        ),
        (
            (
                b"network",
                b"connection",
                b"certificate",
                b"enotcached",
                b"not find a version",
                b"eai_again",
                b"enotfound",
            ),
            "Comprobá el acceso a los repositorios o la caché autorizada. Revisá certificados y proxy.",
        ),
        (
            (b"permission", b"eperm", b"access is denied", b"eacces"),
            "Usá una carpeta local nueva con escritura. Cerrá procesos de esta edición.",
        ),
        ((b"no space", b"enospc", b"disk full"), "Falta espacio en la unidad del proyecto."),
    ):
        if any(marker in data for marker in markers):
            return text
    return "Ejecutá Comprobar.cmd y consultá el diagnóstico del paso en docs/publicacion/instalacion.md."


def main():
    if (
        os.name != "nt"
        or Path.cwd() != ROOT
        or Path(os.environ.get("TEMP", "")).resolve() != ROOT / ".local/tmp"
    ):
        print("Abrí Instalar.cmd desde la carpeta del proyecto.")
        return 1
    if not requisitos.preflight() or not requisitos.writable():
        return 1
    try:
        node = requisitos.checked_node()
    except ValueError as error:
        print(error)
        return 1
    if not requisitos.npm_version(node):
        print("Falta el npm de esta distribución. Abrí Preparar.cmd y elegí Essential.")
        return 1
    tasks = steps(node)
    for step, (title, args) in enumerate(tasks, 1):
        print(f"  [{step}/{len(tasks)}] {title}", flush=True)
        if not args:
            print("        Entorno existente. Se conservará.")
            continue
        try:
            run = subprocess.run(
                args,
                cwd=ROOT,
                stdin=subprocess.DEVNULL,
                stdout=subprocess.PIPE,
                stderr=subprocess.STDOUT,
            )
        except OSError:
            print(f"No se pudo iniciar el paso {step}. Revisá permisos y programas instalados.")
            return 1
        if run.returncode:
            print(f"Falló el paso {step} con código {run.returncode}.")
            print(diagnosis(run.stdout))
            return 1
        print("        Completado.", flush=True)
    return 0


if __name__ == "__main__":
    sys.exit(main())
