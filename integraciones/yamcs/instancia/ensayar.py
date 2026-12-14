"""Prueba acotada con Yamcs 5.14.2 y Java 17. No instala ni descarga componentes."""

import argparse
import hashlib
import io
import json
import os
import shutil
import subprocess
import sys
from pathlib import Path
from tempfile import TemporaryDirectory
from zipfile import ZipFile

from socl.ubicacion import en_unidad_local

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
LOCAL = ROOT / ".local"
TOOLS = LOCAL / "etapa3"
ARCHIVE = TOOLS / "instancia" / "yamcs-5.14.2-win64.zip"
SHA_ZIP = "4c4dcead50cef685aa1c4c2830f912cf3fbab0c6cf7bd57c603e2e57edb471f0"
SHA_ECJ = "97c566b120009c203a2fc8b291f4a9adbc171cf1ccb70f06f6b4e1828c00ce8e"
SHA_TM = "ea15fbdff0a6e694108851b11e08dccd9dfb0e2c8b700c50cc35573d8f1e652d"
SHA_XML = "5dc562cb144f1b77d5d1e60320e323f896e668dbe286c4527076dace39dd22b0"


def checked(path, digest):
    if path.resolve() != path or not path.is_file():
        raise ValueError(
            f"Falta un archivo local en la unidad del proyecto o su ruta contiene enlaces: {path.name}"
        )
    data = path.read_bytes()
    if hashlib.sha256(data).hexdigest() != digest:
        raise ValueError(f"SHA-256 inesperado en {path.name}.")
    return data


def runtime_file(name):
    """Leer la dependencia verificada del aula. El formato de etapa 3 es sólo heredado."""
    if name == ARCHIVE.name:
        older, checksum = ARCHIVE, SHA_ZIP
    elif name == "ecj.jar":
        older, checksum = TOOLS / name, SHA_ECJ
    else:
        raise ValueError("Dependencia de Yamcs desconocida.")
    current = LOCAL / "etapa4" / "yamcs" / "dependencias" / name
    # No ocultar daños de la copia activa eligiendo otra instalación.
    if os.path.lexists(current):
        if current.resolve() != current or current.stat().st_nlink != 1:
            raise ValueError("Dependencia de aula enlazada.")
        return checked(current, checksum)
    return checked(older, checksum)


def prepare(folder, packet):
    for directory in ("classes", "lib", "etc", "cache", "data", "tmp", "home"):
        (folder / directory).mkdir()
    (folder / "telemetria.bin").write_bytes(checked(packet, SHA_TM))
    (folder / "socl.xml").write_bytes(checked(HERE.parent / "socl.xml", SHA_XML))
    (folder / "ecj.jar").write_bytes(checked(TOOLS / "ecj.jar", SHA_ECJ))
    shutil.copyfile(HERE / "Instancia.java", folder / "Instancia.java")
    # Extraer sólo bibliotecas desde los mismos bytes cuya huella se verificó.
    with ZipFile(io.BytesIO(checked(ARCHIVE, SHA_ZIP))) as package:
        for item in package.infolist():
            path = Path(item.filename)
            if path.parent.as_posix() != "yamcs-5.14.2/lib":
                continue
            if path.name.startswith(("yamcs-web-", "yamcs-tse-", "jSerialComm-")):
                continue
            if path.suffix == ".jar" or path.name == "rocksdbjni.dll":
                (folder / "lib" / path.name).write_bytes(package.read(item))
    (folder / "etc" / "yamcs.yaml").write_text(
        "serverId: socl_ensayo\nservices: []\ninstances: []\n"
        "dataDir: data\ncacheDir: cache\nstorageEngines: [rocksdb2]\n",
        encoding="utf-8",
    )
    (folder / "etc" / "yamcs.socl.yaml").write_text(
        "services: []\n"
        "streamConfig:\n  tm: [tm_lote]\n  event: [events_realtime]\n"
        "activities:\n  scriptExecution:\n    enableLocalRunner: false\n"
        "mdb:\n  - type: xtce\n    args:\n      file: socl.xml\n",
        encoding="utf-8",
    )
    (folder / "etc" / "preprocesador.yaml").write_text(
        "timestampOffset: 10\nseqCountOffset: 6\nbyteOrder: BIG_ENDIAN\n"
        "errorDetection: CRC-16-CCIIT\n"
        "timeEncoding: {type: FIXED, epoch: UNIX, size: 8, multiplier: 1}\n",
        encoding="utf-8",
    )
    shutil.copyfile(HERE / "local.policy", folder / "local.policy")


def run(folder, packet):
    from integraciones.continuidad.java17 import java as runtime

    java = runtime()
    if not java:
        raise ValueError("Se requiere el JRE 17 existente.")
    prepare(folder, packet)
    env = {k: os.environ[k] for k in ("SystemRoot", "WINDIR") if k in os.environ}
    env.update(
        TEMP=str(folder / "tmp"),
        TMP=str(folder / "tmp"),
        TMPDIR=str(folder / "tmp"),
        USERPROFILE=str(folder / "home"),
        HOME=str(folder / "home"),
        APPDATA=str(folder / "home"),
        LOCALAPPDATA=str(folder / "home"),
        ROCKSDB_SHAREDLIB_DIR=str(folder / "lib"),
        YAMCS_ETC_DIR=str(folder / "etc"),
        YAMCS_DATA_DIR=str(folder / "data"),
        YAMCS_CACHE_DIR=str(folder / "cache"),
    )
    opts = [
        java,
        "-XX:-UsePerfData",
        "-XX:-CreateCoredumpOnCrash",
        "-XX:ErrorFile=tmp/error.log",
        f"-Djava.io.tmpdir={folder / 'tmp'}",
        f"-Duser.home={folder / 'home'}",
        "-Dfile.encoding=UTF-8",
        "-Djava.awt.headless=true",
        "-Duser.language=en",
        "-Duser.country=US",
    ]

    def execute(*args):
        subprocess.run(
            [*opts, *args],
            cwd=folder,
            env=env,
            stdout=sys.stderr,
            stdin=subprocess.DEVNULL,
            check=True,
            timeout=50,
        )

    classpath = os.pathsep.join(str(p) for p in sorted((folder / "lib").glob("*.jar")))
    execute(
        "-jar",
        "ecj.jar",
        "-17",
        "-proc:none",
        "-encoding",
        "UTF-8",
        "-cp",
        classpath,
        "-d",
        "classes",
        "Instancia.java",
    )
    execute(
        "-Djava.security.manager",
        f"-Djava.security.policy=={(folder / 'local.policy').as_uri()}",
        f"-Djava.library.path={folder / 'lib'}",
        "-cp",
        "classes;lib/*",
        "Instancia",
    )
    result = json.loads((folder / "resultado.json").read_text(encoding="utf-8"))
    if result["sha256_at_subscriber"] != SHA_TM or result["started_services"]:
        raise ValueError("El resultado de la instancia difiere de la referencia.")
    result.update(yamcs="5.14.2", distribution_sha256=SHA_ZIP, xtce_sha256=SHA_XML)
    result["compiler_sha256"] = SHA_ECJ
    result["jni_sha256"] = hashlib.sha256(
        (folder / "lib" / "rocksdbjni.dll").read_bytes()
    ).hexdigest()
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("binario", type=Path)
    source = parser.parse_args().binario.absolute()
    tmp = LOCAL / "tmp"
    if (
        not en_unidad_local(ROOT)
        or tmp.resolve() != tmp
        or source.name != "telemetria.bin"
        or not source.is_relative_to(LOCAL)
        or source.resolve() != source
        or source.relative_to(LOCAL).parts[0].lower() in {"mission", "escenarios", "respaldos"}
    ):
        parser.error(
            "Se requiere una copia sintética de telemetria.bin dentro de .local en la unidad del proyecto."
        )
    # El lanzador usa -I. Incluir sólo la raíz verificada del programa, sin
    # depender del directorio actual, del lote ni del PYTHONPATH del usuario.
    sys.path.append(str(ROOT))
    tmp.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(dir=tmp, prefix="instancia-") as directory:
        result = run(Path(directory), source)
    print(json.dumps(result, sort_keys=True, ensure_ascii=False))


if __name__ == "__main__":
    try:
        main()
    except (ValueError, OSError, subprocess.SubprocessError) as exc:
        sys.exit(f"No se completó el ensayo de instancia. {exc}")
