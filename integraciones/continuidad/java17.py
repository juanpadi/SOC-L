"""Actualizar sólo el JRE de ingeniería del laboratorio. Nunca cambia PATH ni el registro."""

import hashlib
import os
import shutil
import subprocess
import urllib.request
import zipfile

from .paquete import BASE, safe, temp

VERSION = "17.0.21.1"
SHA = "739d8f2fd286dc2736d55cc8c9260980baefd275ad48cda242335bb0f08e0795"
URL = "https://github.com/adoptium/temurin17-binaries/releases/download/jdk-17.0.21.1%2B2/OpenJDK17U-jre_x64_windows_hotspot_17.0.21.1_2.zip"
HOME = BASE / "ingenieria" / "jdk-17.0.21.1+2-jre"


def prepare():
    with temp() as work:
        archive = work / "temurin.zip"
        if not safe(HOME).exists():
            with urllib.request.urlopen(URL, timeout=90) as source, archive.open("xb") as out:
                shutil.copyfileobj(source, out)
            with archive.open("rb") as raw:
                if hashlib.file_digest(raw, "sha256").hexdigest() != SHA:
                    raise ValueError("JRE sin verificar.")
            with zipfile.ZipFile(archive) as package:
                for info in package.infolist():
                    safe(work / info.filename)
                    if not (work / info.filename).is_relative_to(work / HOME.name):
                        raise ValueError("Ruta inesperada en distribución Temurin.")
                package.extractall(work)
            safe(HOME.parent).mkdir(parents=True, exist_ok=True)
            (work / HOME.name).rename(HOME)
        exe = safe(HOME / "bin/java.exe")
        result = subprocess.run(
            [
                exe,
                "-XX:-UsePerfData",
                f"-Duser.home={work}",
                f"-Djava.io.tmpdir={work}",
                "-version",
            ],
            capture_output=True,
            timeout=12,
            check=True,
        )
        if f'version "{VERSION}"'.encode() not in result.stderr:
            raise ValueError("Versión de ingeniería incorrecta.")
        print("Temurin verificado en la unidad del proyecto", VERSION)


def java():
    if safe(HOME).exists():
        exe = safe(HOME / "bin/java.exe")
        if not exe.is_file():
            raise ValueError("Instalación de Java de laboratorio incompleta.")
        return os.fspath(exe)
    return shutil.which("java.exe")
