"""Comparación offline contra las filas del Packet Viewer oficial de Yamcs 5.14.2."""

import argparse
import hashlib
import json
import math
import os
import re
import shutil
import subprocess
import sys
import tarfile
from datetime import UTC, datetime
from io import BytesIO
from itertools import zip_longest
from pathlib import Path
from tempfile import TemporaryDirectory

from socl.archive import IntegrityFault
from socl.telemetria import verificar_lote
from socl.ubicacion import en_unidad_local

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
LOCAL = ROOT / ".local"
TOOLS = LOCAL / "etapa3"
VIEWER = "packet-viewer-5.14.2"
SHA_VIEWER = "b7e251ba496c1b247ced906ff24636b1a168814f83df02ac463cdf499f52ec2d"
SHA_ECJ = "97c566b120009c203a2fc8b291f4a9adbc171cf1ccb70f06f6b4e1828c00ce8e"
UNITS = dict(
    utc="ms",
    t="s",
    solar="W",
    load="W",
    battery="%",
    voltage="V",
    temp="degC",
    lat="deg",
    lon="deg",
    alt_km="km",
    speed_kms="km/s",
    el="deg",
    az="deg",
    range_km="km",
)
HEADER = dict(version=0, type=0, secondary=0, apid=42, flags=3, length=69, profile=1, reserved=0)


def check(valid, field):
    if not valid:
        raise ValueError(f"Verificación de Yamcs fallida · {field}")


def digest(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def local(path):
    check(en_unidad_local(path) and path.resolve() == path and path.is_relative_to(LOCAL), path)
    if path.is_file():
        check(path.stat().st_nlink == 1, path)
    return path


def compare(reference, decoded):
    """El visor ya terminó. La referencia de ingeniería nunca se le entrega a Java."""
    count = 0
    previous = None
    same_time = []
    max_error = 0.0
    with reference.open(encoding="utf-8") as rows, decoded.open(encoding="utf-8") as received:
        for count, (a, b) in enumerate(zip_longest(rows, received), 1):
            check(a and b, f"longitud de la serie, fila {count}")
            expected, yamcs = json.loads(a), json.loads(b)
            values = yamcs["values"]
            check(yamcs["units"] == UNITS, f"unidades de TM {count}")
            check(values.keys() == expected.keys() | HEADER.keys() | {"count", "crc"}, "campos")
            check(yamcs["generation_ms"] == expected["utc"], f"hora de TM {count}")
            check(yamcs["sequence"] == expected["seq"] == count, f"secuencia de TM {count}")
            for k, v in (expected | HEADER | {"count": count % 16384}).items():
                actual = values[k]
                if type(v) is float:
                    check(type(actual) in (int, float) and math.isfinite(actual), k)
                    diff = abs(v - actual)
                    check(diff <= 1e-9, f"{k} en TM {count}")
                    max_error = max(max_error, diff)
                else:
                    check(type(v) is type(actual) and actual == v, f"{k} en TM {count}")
            if expected["utc"] == previous:
                same_time.append([count - 1, count])
            previous = expected["utc"]
    check(count > 0, "serie vacía")
    return dict(packets=count, fields=count * 19, same_utc_pairs=same_time, max_abs_error=max_error)


def _libraries(work):
    # Sólo los JAR de la distribución con huella fijada. Sin extraer rutas de terceros.
    bundle = local(TOOLS / f"{VIEWER}.tar.gz")
    binary = bundle.read_bytes()
    check(hashlib.sha256(binary).hexdigest() == SHA_VIEWER, bundle.name)
    libs = work / "lib"
    libs.mkdir()
    with tarfile.open(fileobj=BytesIO(binary), mode="r:gz") as archive:
        for item in archive:
            if item.isfile() and re.fullmatch(VIEWER + r"/lib/[^/\\:]+\.jar", item.name):
                with (
                    archive.extractfile(item) as source,
                    (libs / Path(item.name).name).open("xb") as jar,
                ):
                    shutil.copyfileobj(source, jar)
    return os.pathsep.join(str(p.relative_to(work)) for p in sorted(libs.glob("*.jar")))


def _run(work, interactive):
    from integraciones.continuidad.java17 import java as runtime

    java = runtime()
    check(java, "falta el runtime Java 17")
    ecj = work / "ecj.jar"
    shutil.copyfile(local(TOOLS / ecj.name), ecj)
    check(digest(ecj) == SHA_ECJ, ecj.name)
    cp = _libraries(work)
    env = {
        key: os.environ[key]
        for key in ("SystemRoot", "WINDIR", "PATH", "COMSPEC")
        if key in os.environ
    }
    env.update(
        {
            key: str(work)
            for key in ("TEMP", "TMP", "TMPDIR", "USERPROFILE", "HOME", "LOCALAPPDATA", "APPDATA")
        }
    )
    runtime = [
        java,
        "-XX:-UsePerfData",
        "-XX:-CreateCoredumpOnCrash",
        "-XX:ErrorFile=error.log",
        "-Xmx512m",
        f"-Duser.home={work}",
        f"-Djava.io.tmpdir={work}",
        "-Djava.util.prefs.PreferencesFactory=Preferencias",
        "-Dfile.encoding=UTF-8",
        "-Dsun.java2d.d3d=false",
    ]
    opts = dict(cwd=work, env=env, check=True)
    version = subprocess.run([*runtime, "-version"], capture_output=True, timeout=10, **opts)
    check(b'version "17.' in version.stderr, "se requiere Java 17 con java.desktop")
    subprocess.run(
        [
            *runtime,
            "-jar",
            str(ecj),
            "-17",
            "-proc:none",
            "-encoding",
            "UTF-8",
            "-d",
            "classes",
            "-cp",
            cp,
            str(HERE / "EnsayoViewer.java"),
            str(HERE / "Preferencias.java"),
        ],
        timeout=60,
        **opts,
    )
    secure = [
        *runtime,
        f"-Dsocl.libs={work / 'lib'}",
        "-Djava.security.manager",
        "-Djava.security.policy==" + (HERE / "visor.policy").as_uri(),
        "-cp",
        "classes;lib/*;etc",
    ]
    command = [*secure, "EnsayoViewer", str(LOCAL / "mission" / "mission.sqlite")]
    if interactive:
        command.append("--abrir")
    subprocess.run(command, timeout=None if interactive else 100, **opts)


def viewer(batch, output, *, interactive=False):
    local(batch)
    local(output)
    for name in ("telemetria.bin", "manifiesto.json", "referencia.jsonl"):
        local(batch / name)
    manifest = verificar_lote(batch)
    if output.exists():
        raise FileExistsError(f"Ya existe {output}")
    output.parent.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(dir=output.parent, prefix=".visor-") as tmp:
        work = Path(tmp)
        for folder in ("etc/log", "cache", "classes"):
            (work / folder).mkdir(parents=True)
        for name in ("packet-viewer.yaml", "mdb.yaml"):
            shutil.copyfile(HERE / name, work / "etc" / name)
        shutil.copyfile(HERE / "socl.xml", work / "socl.xml")
        packet = work / "telemetria.bin"
        shutil.copyfile(batch / packet.name, packet)
        check(digest(packet) == manifest["files"][packet.name]["sha256"], "copia de paquetes")
        check(digest(work / "socl.xml") == manifest["xtce_sha256"], "copia de diccionario")
        _run(work, interactive)
        check(digest(packet) == manifest["files"][packet.name]["sha256"], "conservación del lote")
        result = compare(batch / "referencia.jsonl", work / "yamcs.jsonl")
        check(verificar_lote(batch) == manifest, "el lote cambió durante la comparación")
        check(result["packets"] == manifest["tm_count"], "cantidad de paquetes")
        check(len(result["same_utc_pairs"]) == manifest["same_utc_pairs"], "pares de igual UTC")
        result.update(
            viewer=VIEWER, packet_sha256=digest(packet), xtce_sha256=manifest["xtce_sha256"]
        )
        stage = work / "resultado"
        stage.mkdir()
        for name in ("yamcs.jsonl", "packet-viewer.png"):
            (work / name).rename(stage / name)
        (stage / "comparacion.json").write_text(
            json.dumps(result, indent=2) + "\n", encoding="utf-8"
        )
        stage.rename(output)
    return result


def main():
    from socl.__main__ import label, location

    parser = argparse.ArgumentParser(prog="Yamcs.cmd", allow_abbrev=False)
    parser.add_argument("lote", type=label)
    parser.add_argument("--abrir", action="store_true", help="Abrir también el visor oficial.")
    args = parser.parse_args()
    batch = location("telemetria", args.lote)
    dest = location("yamcs", args.lote)
    dest.mkdir(parents=True, exist_ok=True)
    dest /= datetime.now(UTC).strftime("%Y%m%d-%H%M%S-%f")
    result = viewer(batch, dest, interactive=args.abrir)
    print(f"Yamcs · {result['packets']} paquetes · {result['fields']} valores contrastados.")
    print("Resultados en", dest)


if __name__ == "__main__":
    try:
        main()
    except (OSError, IntegrityFault, ValueError, subprocess.SubprocessError) as exc:
        sys.exit(f"Comparación interrumpida. {exc}")
