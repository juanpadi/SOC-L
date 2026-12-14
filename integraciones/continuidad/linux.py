"""Copia fría y ensayo aislado del Linux de SOCL. El contenedor exterior aporta el cifrado."""

import hashlib
import hmac
import json
import subprocess
import time
from pathlib import Path

from integraciones.laboratorio.linux import WSL
from socl.ubicacion import en_unidad_local

HERE = Path(__file__).resolve().parent
BASE = HERE.parents[1] / ".local" / "etapa5"


def _path(value):
    path = Path(value).absolute()
    if (
        not en_unidad_local(BASE)
        or path.name != "linux.tar.gz"
        or not path.is_relative_to(BASE)
        or ".." in path.parts
        or path.resolve() != path
        or path.is_symlink()
        or path.is_junction()
        or (path.exists() and (not path.is_file() or path.stat().st_nlink != 1))
    ):
        raise ValueError(
            "La copia de Linux requiere un archivo privado en la unidad del proyecto sin enlaces."
        )
    return path


def _command(script):
    if WSL != ["wsl.exe", "-d", "SOCL-Lab", "-u", "root", "--cd", "/", "--exec"]:
        raise ValueError("Se requiere la distribución exclusiva SOCL-Lab.")
    return [*WSL, "/bin/bash", "-ec", (HERE / script).read_text(encoding="utf8")]


def _sha(stream):
    if stream.read(3) != b"\x1f\x8b\x08":
        raise ValueError("La salida de SOCL-Lab no es un gzip válido.")
    stream.seek(0)
    digest = hashlib.file_digest(stream, "sha256").hexdigest()
    stream.seek(0)
    return digest


def exportar(destino):
    """Recibe un directorio privado existente y un nombre nuevo, nunca sobrescribe."""
    start = time.monotonic()
    path = _path(destino)
    target = path.open("xb")
    try:
        with target:
            process = subprocess.run(
                _command("linux_exportar.sh"),
                stdin=subprocess.DEVNULL,
                stdout=target,
                stderr=subprocess.PIPE,
                timeout=900,
            )
        if process.returncode == 42:
            raise RuntimeError(
                "Se requiere una parada limpia de todos los servicios del laboratorio."
            )
        if process.returncode:
            raise RuntimeError(f"Falló la copia fría de SOCL-Lab ({process.returncode}).")
        with path.open("rb") as stream:
            return {
                "bytes": path.stat().st_size,
                "sha256": _sha(stream),
                "seconds": round(time.monotonic() - start, 3),
            }
    except BaseException:
        path.unlink(missing_ok=True)
        raise


def restaurar(origen, sha256):
    """Sólo para una copia propia con el digest del manifiesto ya autenticado."""
    start = time.monotonic()
    path = _path(origen)
    with path.open("rb") as stream:
        if not hmac.compare_digest(_sha(stream), sha256):
            raise ValueError("El componente Linux difiere del manifiesto autenticado.")
        code = (HERE / "linux_prueba.py").read_text(encoding="utf8")
        command = [*_command("linux_restaurar.sh"), "socl-prueba", code]
        process = subprocess.run(command, stdin=stream, capture_output=True, timeout=360)
    if process.returncode:
        stage = process.stdout.decode("ascii", "replace").strip()
        if not stage.isidentifier() or len(stage) > 60 or not stage.isascii():
            stage = "preparacion"
        raise RuntimeError(
            f"Falló la recuperación aislada de Linux en {stage} ({process.returncode})."
        )
    report = json.loads(process.stdout)
    report["seconds"] = round(time.monotonic() - start, 3)
    return report
