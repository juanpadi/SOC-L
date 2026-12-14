"""Ejecuta el procesador de Yamcs en una instancia descartable exclusivamente local."""

import hashlib
import io
import json
import os
import shutil
import subprocess
import threading
from pathlib import Path
from tempfile import TemporaryDirectory
from zipfile import ZipFile

from integraciones.yamcs.instancia import ensayar
from socl.ubicacion import en_unidad_local

from .perfil import (
    APID,
    CHANNELS,
    FINGERPRINT,
    PARAMETROS,
    PROFILE,
    SIZE,
    TAGS,
    analizar,
    check,
    encode_tm,
    xmldb,
)

HERE = Path(__file__).resolve().parent
LOCK = threading.Lock()


def _prepare(work, data):
    for folder in ("lib", "etc", "classes", "cache", "tmp", "home", "data"):
        (work / folder).mkdir()
    (work / "telemetria.bin").write_bytes(data)
    (work / "socl.xml").write_bytes(xmldb())
    (work / "ecj.jar").write_bytes(ensayar.checked(ensayar.TOOLS / "ecj.jar", ensayar.SHA_ECJ))
    shutil.copyfile(HERE / "Ingenieria.java", work / "Ingenieria.java")
    shutil.copyfile(ensayar.HERE / "local.policy", work / "local.policy")
    with ZipFile(io.BytesIO(ensayar.checked(ensayar.ARCHIVE, ensayar.SHA_ZIP))) as package:
        for member in package.infolist():
            path = Path(member.filename)
            if path.parent.as_posix() != "yamcs-5.14.2/lib":
                continue
            if path.name.startswith(("yamcs-web-", "yamcs-tse-", "jSerialComm-")):
                continue
            if path.suffix == ".jar" or path.name == "rocksdbjni.dll":
                (work / "lib" / path.name).write_bytes(package.read(member))
    for name, text in {
        "yamcs": "serverId: lector6\nservices: []\ninstances: []\n"
        "dataDir: data\ncacheDir: cache\nstorageEngines: [rocksdb2]\n",
        "yamcs.socl": "services: []\nstreamConfig:\n  event: [events_realtime]\n"
        "activities:\n  scriptExecution:\n    enableLocalRunner: false\n"
        "mdb:\n  - type: xtce\n    args:\n      file: socl.xml\n",
        "preprocesador": "timestampOffset: 10\nseqCountOffset: 6\nbyteOrder: BIG_ENDIAN\n"
        "errorDetection: CRC-16-CCIIT\n"
        "timeEncoding: {type: FIXED, epoch: UNIX, size: 8, multiplier: 1}\n",
    }.items():
        (work / "etc" / f"{name}.yaml").write_text(text, encoding="utf-8")


def _execute(work, data):
    from integraciones.continuidad.java17 import HOME, java

    exe = java()
    check(exe and Path(exe).resolve() == HOME / "bin/java.exe", "Falta Java privado.")
    _prepare(work, data)
    env = {key: os.environ[key] for key in ("SystemRoot", "WINDIR") if key in os.environ}
    env.update({k: str(work / "tmp") for k in ("TMP", "TEMP", "TMPDIR")})
    env.update({k: str(work / "home") for k in ("HOME", "USERPROFILE", "APPDATA", "LOCALAPPDATA")})
    env.update(
        ROCKSDB_SHAREDLIB_DIR=str(work / "lib"),
        YAMCS_ETC_DIR=str(work / "etc"),
        YAMCS_DATA_DIR=str(work / "data"),
        YAMCS_CACHE_DIR=str(work / "cache"),
    )
    opts = [
        exe,
        "-XX:-UsePerfData",
        "-XX:-CreateCoredumpOnCrash",
        "-XX:ErrorFile=tmp/error.log",
        "-XX:ActiveProcessorCount=2",
        "-Xmx256m",
        "-Djava.awt.headless=true",
        f"-Djava.io.tmpdir={work / 'tmp'}",
        f"-Duser.home={work / 'home'}",
        "-Dfile.encoding=UTF-8",
        "-Duser.language=en",
        "-Duser.country=US",
    ]

    def run(*args):
        subprocess.run(
            [*opts, *args],
            cwd=work,
            env=env,
            stdin=subprocess.DEVNULL,
            capture_output=True,
            timeout=30,
            check=True,
            creationflags=subprocess.CREATE_NO_WINDOW,
        )

    classpath = os.pathsep.join(str(p) for p in sorted((work / "lib").glob("*.jar")))
    run(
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
        "Ingenieria.java",
    )
    run(
        "-Djava.security.manager",
        f"-Djava.security.policy=={(work / 'local.policy').as_uri()}",
        f"-Djava.library.path={work / 'lib'}",
        "-cp",
        "classes;lib/*",
        "Ingenieria",
        str(len(data) // SIZE),
        str(SIZE),
    )


def _verified(row, packet, record):
    """Contraste independiente. Las indicaciones devueltas nacen en ParameterAlarmChecker."""
    expectation = {
        "version": 0,
        "type": 0,
        "secondary": 0,
        "apid": APID,
        "flags": 3,
        "count": row["seq"] % 16384,
        "length": SIZE - 7,
        "profile": PROFILE,
        "schema": FINGERPRINT,
        "crc": int.from_bytes(packet[-2:], "big"),
        **{k: row[k] for k in TAGS},
        **row["values"],
        **{f"Q_{k}": row["quality"].get(k, "GOOD") for k in CHANNELS},
    }
    check(record["values"] == expectation, "Yamcs produjo valores distintos de SOCL.")
    for k, v in expectation.items():
        if type(v) in (bool, str):
            check(type(record["values"][k]) is type(v), "Tipo de dato inesperado en Yamcs.")
    limits = {}
    for k, spec in PARAMETROS.items():
        if "min" in spec or "max" in spec:
            value = row["values"][k]
            good = spec.get("min", value) <= value <= spec.get("max", value)
            limits[k] = "IN_LIMITS" if good else "WARNING"
    check(limits == record["limits"], "Discrepancia en verificación de límites.")
    return record["limits"]


def _compare(work, rows, data, status):
    history = {}
    with (work / "resultado.jsonl").open(encoding="utf-8") as response:
        for n, (row, line) in enumerate(zip(rows, response, strict=True)):
            record = json.loads(line)
            if n == 0:
                units = {k: "ms" for k in TAGS[1:]}
                units.update(
                    {k: spec["unit"] for k, spec in PARAMETROS.items() if spec.get("unit")}
                )
                check(record["units"] == units, "Unidades de Yamcs incompatibles.")
                check(record["commands"] == 0 and record["links"] == 0, "Instancia con mandos.")
                info = {k: record[k] for k in ("java", "links", "commands")}
            levels = _verified(row, data[n * SIZE : (n + 1) * SIZE], record)
            history.setdefault((row["utc"], row["seq"]), (levels, record["values"]))

    previous = {}
    alarms = []
    for (utc, seq), (limits, values) in sorted(history.items()):
        for key, level in limits.items():
            if level != previous.get(key, "IN_LIMITS"):
                alarms.append(
                    dict(
                        seq=seq,
                        utc=utc,
                        id=key,
                        value=values[key],
                        unit=PARAMETROS[key]["unit"],
                        level=level,
                        quality=values[f"Q_{key}"],
                    )
                )
        previous = limits
    return dict(
        **info,
        **status,
        heap_after_bytes=record["heap_after_bytes"],
        engine="Yamcs 5.14.2",
        compared=len(CHANNELS) * len(rows),
        sha256=hashlib.sha256(data).hexdigest(),
        xtce_sha256=hashlib.sha256(xmldb()).hexdigest(),
        limits=limits,
        alarms=alarms,
        last={k: values[k] for k in CHANNELS},
        last_quality={k: values[f"Q_{k}"] for k in CHANNELS if values[f"Q_{k}"] != "GOOD"},
    )


def yamcs(rows, *, now=None):
    status = analizar(rows, now=now)
    check(rows and not status["conflicts"], "Se requiere un lote sin conflictos.")
    tmp = ensayar.LOCAL / "tmp"
    check(en_unidad_local(ensayar.ROOT) and tmp.resolve() == tmp, "Se requiere un disco local.")
    if not LOCK.acquire(blocking=False):
        raise RuntimeError("Lector Yamcs en uso.")
    try:
        check(shutil.disk_usage(tmp).free >= 512 * 1024 * 1024, "Espacio insuficiente.")
        data = b"".join(map(encode_tm, rows))
        with TemporaryDirectory(dir=tmp, prefix="ingenieria-") as directory:
            work = Path(directory)
            _execute(work, data)
            return _compare(work, rows, data, status)
    finally:
        LOCK.release()
