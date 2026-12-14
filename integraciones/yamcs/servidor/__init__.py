"""Yamcs 5.14.2 local. El único flujo de entrada acepta copias de paquetes de TM."""

import base64
import hashlib
import io
import json
import msvcrt
import os
import secrets
import socket
import subprocess
import time
import urllib.request
import zipfile
from datetime import datetime
from pathlib import Path
from tempfile import NamedTemporaryFile
from xml.etree import ElementTree as ET

from socl.paquete import PACKET_SIZE, decode_tm
from socl.ubicacion import en_unidad_local

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
BASE = ROOT / ".local" / "etapa4" / "yamcs"
OLD = ROOT / ".local" / "etapa3"
HOST = "127.0.0.2"
URL = f"http://{HOST}:18090"
ZIP = "yamcs-5.14.2-win64.zip"
SHA_ZIP = "4c4dcead50cef685aa1c4c2830f912cf3fbab0c6cf7bd57c603e2e57edb471f0"
SHA_ECJ = "97c566b120009c203a2fc8b291f4a9adbc171cf1ccb70f06f6b4e1828c00ce8e"
ORIGIN = "https://github.com/yamcs/yamcs/releases/download/yamcs-5.14.2/"
ECLIPSE = "https://repo.maven.apache.org/maven2/org/eclipse/jdt/ecj/3.38.0/ecj-3.38.0.jar"


def _safe(path):
    if not en_unidad_local(path) or path.resolve() != path or not path.is_relative_to(BASE):
        raise ValueError("Yamcs requiere una carpeta propia en la unidad del proyecto sin enlaces.")
    return path


def _port(home):
    return 18090 if _safe(home) == BASE else 18091


def _url(home):
    return f"http://{HOST}:{_port(home)}"


def _write(path, body):
    _safe(path)
    with NamedTemporaryFile(dir=path.parent, delete=False) as target:
        target.write(body)
        target.flush()
        os.fsync(target.fileno())
    try:
        os.replace(target.name, path)
    finally:
        Path(target.name).unlink(missing_ok=True)


def _tool(home, previous, url, sha):
    local = _safe(home / "dependencias" / previous.name)
    if previous.is_file() and previous.resolve() == previous:
        data = previous.read_bytes()
    elif local.is_file():
        data = local.read_bytes()
    else:
        with urllib.request.urlopen(url, timeout=90) as response:
            data = response.read(48 * 1024 * 1024)
    if hashlib.sha256(data).hexdigest() != sha:
        raise ValueError(f"SHA-256 incorrecto para {previous.name}.")
    if not previous.is_file() and not local.is_file():
        _write(local, data)
    return data


def _java(home):
    from integraciones.continuidad.java17 import java as runtime

    java = runtime()
    if not java:
        raise RuntimeError("Se necesita el JRE 17 local.")
    env = {k: os.environ[k] for k in ("SystemRoot", "WINDIR") if k in os.environ}
    for name in ("TEMP", "TMP", "TMPDIR"):
        env[name] = str(home / "tmp")
    for name in ("HOME", "USERPROFILE", "APPDATA", "LOCALAPPDATA"):
        env[name] = str(home / "home")
    env.update(
        ROCKSDB_SHAREDLIB_DIR=str(home / "lib"),
        YAMCS_ETC_DIR=str(home / "etc"),
        YAMCS_DATA_DIR=str(home / "data"),
        YAMCS_CACHE_DIR=str(home / "cache"),
    )
    args = [
        java,
        "-XX:-UsePerfData",
        "-XX:-CreateCoredumpOnCrash",
        "-XX:ErrorFile=tmp/error.log",
        f"-Djava.io.tmpdir={home / 'tmp'}",
        f"-Duser.home={home / 'home'}",
        "-Dfile.encoding=UTF-8",
        "-Djava.awt.headless=true",
        "-Duser.language=en",
        "-Duser.country=US",
        "-XX:ActiveProcessorCount=3",
        "-Xms64m",
        "-Xmx384m",
    ]
    return args, env


def _dictionary():
    ns = "http://www.omg.org/spec/XTCE/20180204"
    ET.register_namespace("", ns)
    tree = ET.parse(HERE.parent / "socl.xml")
    for name, xml in (
        ("Modo", '<EnumerationAlarm enumerationLabel="SAFE" alarmLevel="warning"/>'),
        (
            "Temperatura",
            '<StaticAlarmRanges><WarningRange maxInclusive="38"/><CriticalRange maxExclusive="45"/></StaticAlarmRanges>',
        ),
        (
            "Reserva",
            '<StaticAlarmRanges><WarningRange minInclusive="35"/><CriticalRange minExclusive="25"/></StaticAlarmRanges>',
        ),
    ):
        node = tree.find(f".//*[@name='{name}']")
        if node is None:
            raise ValueError(f"Falta el tipo {name} en XTCE.")
        node.append(ET.fromstring(f'<DefaultAlarm xmlns="{ns}">{xml}</DefaultAlarm>'))
    return ET.tostring(tree.getroot(), encoding="utf-8", xml_declaration=True)


def _users(home):
    path = _safe(home / "acceso.json")
    if not path.exists():
        values = {key: secrets.token_urlsafe(24) for key in ("consulta", "estado_socl", "firma")}
        _write(path, json.dumps(values).encode())
    values = json.loads(path.read_bytes())
    users = {}
    for name, role in (("consulta", "Consulta"), ("estado_socl", "Estado")):
        salt = secrets.token_bytes(24)
        key = hashlib.pbkdf2_hmac("sha1", values[name].encode(), salt, 120000, 24)
        users[name] = dict(password=f"120000:{salt.hex()}:{key.hex()}", roles=[role])
    _write(home / "etc/users.yaml", json.dumps(users).encode())
    return values["firma"]


def _active(home):
    lock = _safe(home / "proceso.lock")
    if not lock.exists():
        return False
    with lock.open("r+b") as stream:
        try:
            msvcrt.locking(stream.fileno(), msvcrt.LK_NBLCK, 1)
        except OSError:
            return True
        msvcrt.locking(stream.fileno(), msvcrt.LK_UNLCK, 1)
    return False


def instalar(home=BASE):
    if _active(home):
        if not pid(home):
            raise RuntimeError("Yamcs está cambiando de estado.")
        _check_install(home)
        return
    for name in (
        "etc",
        "lib",
        "data",
        "cache",
        "home",
        "tmp",
        "classes",
        "entrada",
        "dependencias",
    ):
        _safe(home / name).mkdir(exist_ok=True, parents=True)
    package = _tool(home, OLD / "instancia" / ZIP, ORIGIN + ZIP, SHA_ZIP)
    compiler = _tool(home, OLD / "ecj.jar", ECLIPSE, SHA_ECJ)
    _write(home / "dependencias/ecj.jar", compiler)
    libraries = set()
    with zipfile.ZipFile(io.BytesIO(package)) as source:
        for item in source.infolist():
            path = Path(item.filename)
            if path.parent.as_posix() != "yamcs-5.14.2/lib":
                continue
            if path.name.startswith(("yamcs-tse-", "jSerialComm-")):
                continue
            if path.suffix == ".jar" or path.name == "rocksdbjni.dll":
                _write(home / "lib" / path.name, source.read(item))
                libraries.add("lib/" + path.name)
    key = _users(home)
    port = str(_port(home)).encode()
    for file in HERE.glob("*.yaml"):
        body = file.read_bytes().replace(b"port: 18090", b"port: " + port)
        _write(home / "etc" / file.name, body.replace(b"@SECRET@", key.encode()))
    policy = (
        (HERE / "servidor.policy").read_bytes().replace(b"localhost:18090", b"localhost:" + port)
    )
    if _safe(home / "oidc.key").is_file():
        from .identidad import configurar

        policy = configurar(home, policy)
    _write(home / "etc/servidor.policy", policy)
    _write(home / "etc/socl.xml", _dictionary())
    java, env = _java(home)
    cp = os.pathsep.join(p for p in sorted(libraries) if p.endswith(".jar"))
    subprocess.run(
        [
            *java,
            "-jar",
            "dependencias/ecj.jar",
            "-17",
            "-proc:none",
            "-encoding",
            "UTF-8",
            "-cp",
            cp,
            "-d",
            "classes",
            str(HERE / "ServidorLocal.java"),
            str(HERE / "ConsultaOIDC.java"),
            str(HERE.parent / "Preferencias.java"),
        ],
        env=env,
        cwd=home,
        check=True,
        timeout=60,
        creationflags=subprocess.CREATE_NO_WINDOW,
    )
    files = libraries | {
        "classes/Preferencias.class",
        "classes/Preferencias$Node.class",
        "classes/ServidorLocal.class",
        "classes/ConsultaOIDC.class",
        "etc/processor.yaml",
        "etc/roles.yaml",
        "etc/security.yaml",
        "etc/yamcs.yaml",
        "etc/yamcs.socl.yaml",
        "etc/users.yaml",
        "etc/socl.xml",
        "etc/servidor.policy",
    }
    signature = _fingerprints(home, files)
    _write(home / "instalado.json", json.dumps(signature, sort_keys=True).encode())


def _fingerprints(home, expected):
    files = {
        p.relative_to(home).as_posix()
        for name in ("lib", "etc", "classes")
        for p in _safe(home / name).iterdir()
    }
    if files != set(expected):
        raise ValueError("Archivos inesperados o faltantes en la instalación de Yamcs.")
    return {p: hashlib.sha256(_safe(home / p).read_bytes()).hexdigest() for p in files}


def _check_install(home):
    files = json.loads(_safe(home / "instalado.json").read_bytes())
    if _fingerprints(home, files) != files:
        raise ValueError("Cambió la instalación de Yamcs. Revisá sus archivos.")
    for name in ("entrada", "data", "cache", "home", "tmp"):
        _safe(home / name)
    return os.pathsep.join(["classes"] + [p for p in files if p.endswith(".jar")])


def pid(home=BASE):
    path = _safe(home / "listo")
    return int(path.read_text(encoding="ascii")) if path.exists() and _active(home) else None


def iniciar(home=BASE):
    if _active(home):
        if pid(home):
            return pid(home)
        raise RuntimeError("Yamcs está cambiando de estado.")
    cp = _check_install(home)
    with socket.socket() as probe:
        probe.bind((HOST, _port(home)))
    (home / "listo").unlink(missing_ok=True)
    java, env = _java(home)
    args = [
        *java,
        "-Djava.security.manager",
        f"-Djava.security.policy=={(home / 'etc/servidor.policy').as_uri()}",
        "-Djava.util.logging.manager=org.yamcs.logging.YamcsLogManager",
        "-Djava.util.prefs.PreferencesFactory=Preferencias",
        f"-Djava.library.path={home / 'lib'}",
        "-cp",
        cp,
        "ServidorLocal",
    ]
    log = _safe(home / "yamcs.log")
    if log.exists() and log.stat().st_size > 4 * 1024 * 1024:
        log.replace(_safe(home / "yamcs.anterior.log"))
    with log.open("ab") as output:
        process = subprocess.Popen(
            args,
            env=env,
            cwd=home,
            stdin=subprocess.DEVNULL,
            stdout=output,
            stderr=subprocess.STDOUT,
            creationflags=subprocess.CREATE_NO_WINDOW | subprocess.CREATE_NEW_PROCESS_GROUP,
        )
    for _ in range(240):
        if process.poll() is not None:
            break
        if pid(home) == process.pid:
            return process.pid
        time.sleep(0.25)
    raise RuntimeError(f"Yamcs no confirmó su inicio. Revisá {log}.")


def detener(home=BASE):
    current = pid(home)
    if not current:
        if _active(home):
            raise RuntimeError("Yamcs está cambiando de estado.")
        return
    _write(home / "detener", str(current).encode())
    for _ in range(180):
        if not _active(home):
            return
        time.sleep(0.25)
    raise RuntimeError("Yamcs aún no completó el cierre normal.")


def entregar(datos: bytes, home=BASE) -> int:
    if type(datos) is not bytes or not datos or len(datos) % PACKET_SIZE:
        raise ValueError("Se requieren paquetes completos de SOCL.")
    first = None
    for offset in range(0, len(datos), PACKET_SIZE):
        seq = decode_tm(datos[offset : offset + PACKET_SIZE])["seq"]
        if first is None:
            first = seq
        if seq != first + offset // PACKET_SIZE or seq > 0x7FFFFFFF:
            raise ValueError("Secuencia fuera del perfil de Yamcs.")
    # FilePollingTmDataLink elimina lo importado. Sólo se publican copias cerradas.
    inbox = _safe(home / "entrada")
    destination = _safe(inbox / f"{first:010d}-{seq:010d}.bin")
    with NamedTemporaryFile(dir=_safe(home / "tmp"), delete=False) as f:
        f.write(datos)
        f.flush()
        os.fsync(f.fileno())
    try:
        try:
            Path(f.name).rename(destination)
        except FileExistsError:
            if destination.read_bytes() != datos:
                raise ValueError("Hay otro lote pendiente para esta secuencia.") from None
    finally:
        Path(f.name).unlink(missing_ok=True)
    return len(datos) // PACKET_SIZE


class _NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *args):
        return None


def api(route, home=BASE, user="consulta"):
    if not route.startswith("/api/") or not pid(home):
        raise RuntimeError("El servidor de Yamcs no está listo.")
    if user not in ("consulta", "estado_socl", None):
        raise ValueError("Identidad de Yamcs desconocida.")
    headers = {"Accept": "application/json"}
    if user:
        password = json.loads(_safe(home / "acceso.json").read_bytes())[user]
        token = base64.b64encode(f"{user}:{password}".encode()).decode()
        headers["Authorization"] = f"Basic {token}"
    request = urllib.request.Request(_url(home) + route, method="GET", headers=headers)
    client = urllib.request.build_opener(urllib.request.ProxyHandler({}), _NoRedirect())
    with client.open(request, timeout=1.2 if user == "estado_socl" else 8) as result:
        body = result.read()
        return json.loads(body) if body else {}


def _ms(text):
    return round(datetime.fromisoformat(text).timestamp() * 1000)


def estado(home=BASE):
    state = dict(
        available=False,
        connected=False,
        url=_url(home),
        last_seq=None,
        last_utc=None,
        received_at=None,
        error=None,
    )
    try:
        links = api("/api/links/socl", home, "estado_socl")
        state["available"] = True
        state["connected"] = any(
            link["name"] == "tm_socl" and link["status"] == "OK" for link in links["links"]
        )
        packets = api("/api/archive/socl/packets?order=desc&limit=1", home, "estado_socl").get(
            "packets", []
        )
        if packets:
            packet = packets[0]
            state.update(
                last_seq=int(packet["sequenceNumber"]),
                last_utc=_ms(packet["generationTime"]),
                received_at=_ms(packet["receptionTime"]),
            )
    except (OSError, RuntimeError, KeyError, ValueError) as exc:
        state["error"] = f"Yamcs sin lectura confirmada ({type(exc).__name__})."
    return state
