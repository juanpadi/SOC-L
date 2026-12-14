"""Proveedor local de identidad. Sin servicio Windows, cluster ni exposición LAN."""

import hashlib
import http.client
import json
import os
import secrets
import subprocess
import time
import urllib.request
import zipfile
from pathlib import Path
from tempfile import TemporaryDirectory

from integraciones.yamcs.servidor import ECLIPSE, SHA_ECJ
from socl.ubicacion import en_unidad_local

HERE = Path(__file__).resolve().parent
BASE = HERE.parents[1] / ".local" / "identidad"
HOST = "127.0.0.4"
URL = "http://" + HOST + ":18082"
ISSUER = URL + "/realms/socl"
KC = BASE / "keycloak-26.8.2"
JAVA = BASE / "jdk-21.0.13.1+2-jre/bin/java.exe"
JAR = KC / "lib/quarkus-run.jar"
PACKAGES = (
    (
        "https://github.com/keycloak/keycloak/releases/download/26.8.2/keycloak-26.8.2.zip",
        "321ffee62ec28fab18fe885d8cd62cc814edce72a35cd062dc81b504c1a406b3",
        KC,
    ),
    (
        "https://github.com/adoptium/temurin21-binaries/releases/download/jdk-21.0.13.1%2B2/OpenJDK21U-jre_x64_windows_hotspot_21.0.13.1_2.zip",
        "e15ee1e54a5a3b38027a09cedfa87bc3348d7dd3ce50866dd3d9671d7fffc6c1",
        JAVA,
    ),
)


def safe(p):
    if (
        not en_unidad_local(BASE)
        or not p.is_relative_to(BASE)
        or p.resolve() != p
        or p.is_symlink()
        or p.is_junction()
        or (p.is_file() and p.stat().st_nlink != 1)
    ):
        raise ValueError(
            "Identidad requiere archivos privados en la unidad del proyecto sin enlaces."
        )
    return p


def secret(name, *, create=False):
    p = safe(BASE / (name + ".key"))
    if create and not p.exists():
        with p.open("x", encoding="ascii") as f:
            f.write(secrets.token_urlsafe(36))
    value = p.read_text(encoding="ascii").strip()
    if len(value) < 32:
        raise ValueError("Falta la credencial de servicio.")
    return value


def ready():
    c = http.client.HTTPConnection(HOST, 19082, timeout=1)
    try:
        c.request("GET", "/health/ready")
        r = c.getresponse()
        return r.status == 200 and json.loads(r.read(65536))["status"] == "UP"
    except (OSError, ValueError, KeyError, http.client.HTTPException):
        return False
    finally:
        c.close()


def _java():
    return [
        str(safe(JAVA)),
        "-XX:-UsePerfData",
        "-Xms96m",
        "-Xmx640m",
        "-XX:ActiveProcessorCount=4",
        "-Duser.home=" + str(BASE),
        "-Djava.io.tmpdir=" + str(safe(BASE / "tmp")),
        "-Djava.util.logging.manager=org.jboss.logmanager.LogManager",
        "-Djava.util.concurrent.ForkJoinPool.common.threadFactory=io.quarkus.bootstrap.forkjoin.QuarkusForkJoinWorkerThreadFactory",
        "-Dkc.home.dir=" + str(KC),
        "-Djboss.server.config.dir=" + str(KC / "conf"),
        "-Dkeycloak.theme.dir=" + str(KC / "themes"),
        "-Duser.language=en",
        *[
            "--add-opens=java.base/java." + x + "=ALL-UNNAMED"
            for x in ("util", "util.concurrent", "security", "lang")
        ],
        "--enable-native-access=ALL-UNNAMED",
        "-cp",
        os.pathsep.join(map(str, (safe(JAR), safe(BASE / "classes")))),
    ]


def _download(url, expected):
    def verify(path):
        with path.open("rb") as f:
            if hashlib.file_digest(f, "sha256").hexdigest() != expected:
                raise ValueError("Paquete de identidad sin verificar.")

    p = safe(BASE / url.split("/")[-1])
    if p.exists():
        verify(p)
        return p
    with TemporaryDirectory(dir=BASE) as stage:
        part = safe(Path(stage) / "descarga")
        with urllib.request.urlopen(url, timeout=120) as source, part.open("xb") as f:
            while data := source.read(1024 * 1024):
                f.write(data)
        verify(part)
        part.rename(p)
    return p


def _extract(archive, dest):
    """Publicar sólo la raíz completa y verificada. Conservar instalaciones anteriores."""
    root = safe(BASE / dest.relative_to(BASE).parts[0])
    required = (JAR if dest == KC else dest).relative_to(BASE)
    if root.exists():
        if not safe(BASE / required).is_file():
            raise ValueError("Instalación de identidad incompleta. Se conservó sin cambios.")
        return
    with TemporaryDirectory(dir=BASE) as stage, zipfile.ZipFile(archive) as z:
        for info in z.infolist():
            target = safe(Path(stage) / info.filename)
            if not target.is_relative_to(Path(stage) / root.name) or ":" in info.filename:
                raise ValueError("Contenido ajeno al componente de identidad.")
        z.extractall(stage)
        if not safe(Path(stage) / required).is_file():
            raise ValueError("Paquete de identidad incompleto.")
        (Path(stage) / root.name).rename(root)


def _env():
    return {
        k: v
        for k, v in os.environ.items()
        if not k.upper().startswith(("KC_", "QUARKUS_", "JAVA_", "_JAVA_", "JDK_"))
    }


def install():
    from integraciones.laboratorio.__main__ import protect
    from integraciones.laboratorio.procesos import running

    if running("identidad"):
        raise ValueError("Detené primero el proveedor de identidad.")
    safe(BASE).mkdir(parents=True, exist_ok=True)
    protect([BASE])
    for url, sha, dest in PACKAGES:
        archive = _download(url, sha)
        _extract(archive, dest)
    for name in ("classes", "tmp"):
        safe(BASE / name).mkdir(exist_ok=True)
    ecj = _download(ECLIPSE, SHA_ECJ)
    opts = dict(cwd=BASE, env=_env(), check=True, timeout=150)
    subprocess.run(
        [
            JAVA,
            "-XX:-UsePerfData",
            "-Duser.home=" + str(BASE),
            "-Djava.io.tmpdir=" + str(BASE / "tmp"),
            "-jar",
            ecj,
            "-21",
            "-proc:none",
            "-encoding",
            "UTF-8",
            "-cp",
            JAR,
            "-d",
            "classes",
            HERE / "Proveedor.java",
        ],
        **opts,
    )
    subprocess.run(
        [
            *_java(),
            "io.quarkus.bootstrap.runner.QuarkusEntryPoint",
            "build",
            "--db=dev-file",
            "--health-enabled=true",
        ],
        **opts,
    )
    if not (KC / "data/h2/keycloakdb.mv.db").exists():
        secret("bootstrap", create=True)


def run(announce, stopping):
    import socket

    from . import tema

    for port in (18082, 19082):
        with socket.socket() as probe:
            probe.bind((HOST, port))

    stop = safe(BASE / "detener")
    stop.unlink(missing_ok=True)
    env = _env()
    if (BASE / "bootstrap.key").exists():
        env.update(
            KC_BOOTSTRAP_ADMIN_CLIENT_ID="socl-inicial",
            KC_BOOTSTRAP_ADMIN_CLIENT_SECRET=secret("bootstrap"),
        )
    args = [
        *_java(),
        "Proveedor",
        "start",
        "--optimized",
        "--cache=local",
        "--http-enabled=true",
        "--hostname=" + URL,
        "--http-host=" + HOST,
        "--http-port=18082",
        "--http-management-host=" + HOST,
        "--http-management-port=19082",
        "--log=console,file",
        "--log-level=INFO,org.keycloak.events:DEBUG",
        "--log-file=" + str(safe(BASE / "keycloak.log")),
        "--log-file-output=json",
        "--log-file-rotation-max-file-size=10M",
        "--log-file-rotation-max-backup-index=3",
    ]
    with (
        safe(BASE / "consola.log").open("wb") as log,
        subprocess.Popen(
            args,
            cwd=BASE,
            env=env,
            stdin=subprocess.DEVNULL,
            stdout=log,
            stderr=subprocess.STDOUT,
            creationflags=subprocess.CREATE_NO_WINDOW,
        ) as p,
    ):
        try:
            for _ in range(300):
                if p.poll() is not None:
                    raise RuntimeError("Keycloak no arrancó. Revisá consola.log.")
                if ready():
                    break
                time.sleep(0.25)
            else:
                raise TimeoutError("Keycloak sin disponibilidad.")
            if (BASE / "gestion.key").exists() and not (BASE / "bootstrap.key").exists():
                tema.actualizar_al_iniciar()
            announce()
            while p.poll() is None and not stopping.exists():
                time.sleep(0.3)
        finally:
            stop.touch()
            p.wait(timeout=22)
