"""Preparación privada y arranque de Yamcs 5.14.2, sin descargas ni enlaces externos."""

import hashlib
import io
import json
import os
import secrets
import socket
import subprocess
import time
from pathlib import Path
from tempfile import NamedTemporaryFile
from zipfile import ZipFile

from integraciones.continuidad.custodia import ROOT, private, protect, recover
from integraciones.continuidad.java17 import HOME, VERSION
from integraciones.ingenieria.perfil import FINGERPRINT, SIZE, check
from integraciones.yamcs import servidor
from integraciones.yamcs.instancia import ensayar
from socl.ubicacion import en_unidad_local

from .catalogo import COMANDOS, diccionario, listas

HERE = Path(__file__).resolve().parent
BASE = ROOT / ".local" / "etapa7"
PURPOSE = b"socl.austral.yamcs.v7"
PORT = 18090
OPERATIONS = "127.0.0.8"
VALIDATION = "127.0.0.9"
CAMPUS = "127.0.0.16"


def _client(host):
    check(host in (OPERATIONS, VALIDATION, CAMPUS), "Destino Yamcs incorrecto.")
    return "yamcs-campus" if host == CAMPUS else "yamcs-turno"


def safe(path):
    check(
        en_unidad_local(path)
        and path.is_relative_to(BASE)
        and path.resolve() == path
        and not path.is_symlink()
        and not path.is_junction()
        and not (path.is_file() and path.stat().st_nlink != 1),
        "Ruta de ingeniería insegura.",
    )
    return path


def write(path, data):
    safe(path)
    with NamedTemporaryFile(dir=safe(path.parent), delete=False) as f:
        temp = Path(f.name)
        f.write(data)
        f.flush()
        os.fsync(f.fileno())
    try:
        for i in range(16):
            try:
                temp.replace(path)
                break
            except PermissionError:
                if i == 15:
                    raise
                time.sleep(0.005)
    finally:
        temp.unlink(missing_ok=True)


def compact(value):
    return json.dumps(
        value, ensure_ascii=False, separators=(",", ":"), sort_keys=True, allow_nan=False
    ).encode()


def save(path, value):
    write(path, protect(compact(value), PURPOSE + path.name.encode()))


def saved(path):
    return json.loads(recover(safe(path).read_bytes(), PURPOSE + path.name.encode()))


def identity(home, host, validation):
    from integraciones.identidad import admin

    target = "127.0.0.5" if validation else "127.0.0.4"
    fixed = _client(host)
    check(
        admin.HOST == target and validation is (host == VALIDATION),
        "Destino de identidad incorrecto.",
    )
    path = safe(home / "cliente.dpapi")
    provision = (
        saved(path)
        if not validation and path.exists()
        else dict(
            client="yamcs-ensayo-" + secrets.token_hex(6) if validation else fixed,
            key=secrets.token_urlsafe(36),
            validation=validation,
        )
    )
    check(provision["validation"] == validation, "Ámbito de identidad incompatible.")
    client = provision["client"]
    check(validation or client == fixed, "El cliente pertenece a otro puesto.")
    route = "/clients?clientId=" + client
    url = f"http://{host}:{PORT}"
    cfg = dict(
        clientId=client,
        enabled=True,
        protocol="openid-connect",
        publicClient=False,
        clientAuthenticatorType="client-secret",
        secret=provision["key"],
        standardFlowEnabled=True,
        directAccessGrantsEnabled=False,
        implicitFlowEnabled=False,
        serviceAccountsEnabled=False,
        fullScopeAllowed=False,
        defaultClientScopes=["basic", "profile"],
        optionalClientScopes=[],
        redirectUris=[url + "/oidc-browser-callback"],
        webOrigins=[],
        attributes={
            "post.logout.redirect.uris": url + "/",
            "backchannel.logout.url": url + "/openid/backchannel-logout",
            "backchannel.logout.session.required": "true",
            "access.token.lifespan": "120",
        },
        protocolMappers=[
            dict(
                name="turno",
                protocol="openid-connect",
                protocolMapper="oidc-group-membership-mapper",
                config={
                    "claim.name": "socl_groups",
                    "full.path": "true",
                    "id.token.claim": "true",
                    "access.token.claim": "false",
                    "userinfo.token.claim": "false",
                },
            )
        ],
    )
    clients = admin.request("GET", route)
    if clients:
        check(
            not validation
            and path.exists()
            and len(clients) == 1
            and clients[0]["id"] == provision.get("uid")
            and clients[0]["enabled"]
            and clients[0]["redirectUris"] == cfg["redirectUris"]
            and not any(
                clients[0].get(k)
                for k in (
                    "publicClient",
                    "directAccessGrantsEnabled",
                    "serviceAccountsEnabled",
                    "implicitFlowEnabled",
                )
            ),
            "Cliente preexistente incompatible.",
        )
        return
    admin.request("POST", "/clients", cfg)
    clients = admin.request("GET", route)
    check(len(clients) == 1, "No se confirmó el alta de Yamcs.")
    save(path, {**provision, "uid": clients[0]["id"]})


def _config(home, host, run, config, keys):
    fixed = _client(host)
    validation = host == VALIDATION
    idp = "127.0.0.5" if validation else "127.0.0.4"
    issuer = f"http://{idp}:18082/realms/socl"
    endpoint = issuer + "/protocol/openid-connect"
    check(
        config["validation"] is validation and (validation or config["client"] == fixed),
        "Destino OIDC incompatible.",
    )
    oidc = dict(
        issuer=issuer,
        authorizationEndpoint=endpoint + "/auth",
        tokenEndpoint=endpoint + "/token",
        endSessionEndpoint=endpoint + "/logout",
        jwksUri=endpoint + "/certs",
        clientId=config["client"],
        clientSecret="${socl.client}",
        scope="openid",
        attributes=dict(name=["sub"], displayName=["preferred_username"], email=[]),
    )
    security = dict(
        enabled=True,
        guest=dict(superuser=False),
        accessTokenLifespan=60000,
        authModules=[
            {"class": "Identidad", "args": oidc},
            {
                "class": "org.yamcs.security.YamlAuthModule",
                "args": {"required": False, "hasher": "org.yamcs.security.PBKDF2PasswordHasher"},
            },
        ],
    )
    server = dict(
        serverId="austral_" + run,
        secretKey="${socl.server}",
        dataDir="data/" + run,
        cacheDir="cache",
        storageEngines=["rocksdb2"],
        instances=["austral"],
        services=[{"class": "Servidor", "args": {"address": host, "port": PORT}}],
    )
    salt = secrets.token_bytes(24)
    key = hashlib.pbkdf2_hmac("sha1", keys["monitor"].encode(), salt, 120000, 24)
    users = dict(monitor_socl=dict(password=f"120000:{salt.hex()}:{key.hex()}", roles=["Lector"]))
    for name, data in (("yamcs", server), ("security", security), ("users", users)):
        write(home / "etc" / (name + ".yaml"), compact(data))
    for src in HERE.glob("*.yaml"):
        write(home / "etc" / src.name, src.read_bytes())
    write(
        home / "etc/canal.json",
        compact(
            dict(
                run=run,
                validation=validation,
                lists=listas(),
                commands={code: c["args"] for code, c in COMANDOS.items()},
                ground=True,
                size=SIZE,
                schema=FINGERPRINT,
            )
        ),
    )
    write(home / "etc/austral.xml", diccionario())
    policy = (servidor.HERE / "servidor.policy").read_text(encoding="utf-8")
    policy = policy.replace("127.0.0.2", host)
    policy += '\ngrant { permission java.net.SocketPermission "' + idp + ':18082", "connect"; };\n'
    write(home / "etc/servidor.policy", policy.encode())


# Huellas de la compilación de referencia local. Si se actualiza cualquier insumo,
# ECJ vuelve a compilar. Ni el estado de la misión ni sus claves participan de la caché.
BUILD_INPUT = "63803a72e805af3cae19b9c4985505ed3af21d1af0adea004f5a937e11b31781"
BUILD_OUTPUT = "36489e9465fc031dc960707a649a56c2051c37c6772bf0917327c91724c1845b"


def _digest(files, *settings):
    hashes = {p.name: hashlib.sha256(p.read_bytes()).hexdigest() for p in files}
    return hashlib.sha256(compact([hashes, *settings])).hexdigest()


def _reusable(classes, expected, fingerprint):
    found = {safe(p) for p in classes.iterdir()}
    check(all(p.is_file() and p.name in expected for p in found), "Clases inesperadas.")
    return (
        fingerprint == BUILD_INPUT
        and len(found) == len(expected)
        and all(p.stat().st_size < 1_048_576 for p in found)
        and _digest(found) == BUILD_OUTPUT
    )


def _classpath(home, java, env):
    files = set()
    with ZipFile(io.BytesIO(ensayar.checked(ensayar.ARCHIVE, ensayar.SHA_ZIP))) as package:
        for info in package.infolist():
            path = Path(info.filename)
            if path.parent.as_posix() != "yamcs-5.14.2/lib" or path.name.startswith(
                ("yamcs-tse-", "jSerialComm-")
            ):
                continue
            if path.suffix == ".jar" or path.name == "rocksdbjni.dll":
                item = safe(home / "lib" / path.name)
                raw = package.read(info)
                if not item.exists() or item.read_bytes() != raw:
                    write(item, raw)
                files.add(item)
    check(set((home / "lib").iterdir()) == files, "Librerías inesperadas en Yamcs.")
    cp = os.pathsep.join(sorted("lib/" + p.name for p in files if p.suffix == ".jar"))
    compiler = ensayar.checked(ensayar.TOOLS / "ecj.jar", ensayar.SHA_ECJ)
    jar = safe(home / "ecj.jar")
    if not jar.exists() or jar.read_bytes() != compiler:
        write(jar, compiler)
    sources = [
        HERE / (name + ".java")
        for name in (
            "Centro",
            "Canal",
            "Identidad",
            "Solicitud",
            "Telemetria",
            "Servidor",
            "Mandos",
        )
    ]
    sources.append(servidor.HERE.parent / "Preferencias.java")
    options = [
        "-jar",
        "ecj.jar",
        "-17",
        "-proc:none",
        "-encoding",
        "UTF-8",
        "-cp",
        cp,
        "-d",
        "classes",
    ]
    fingerprint = _digest(sources, VERSION, ensayar.SHA_ZIP, ensayar.SHA_ECJ, options)
    expected = {p.stem + ".class" for p in sources} | {"Preferencias$Node.class"}
    classes = safe(home / "classes")
    if _reusable(classes, expected, fingerprint):
        return cp
    subprocess.run(
        [*java, *options, *sources],
        cwd=home,
        env=env,
        check=True,
        timeout=45,
        creationflags=subprocess.CREATE_NO_WINDOW,
    )
    check(
        {safe(p).name for p in classes.iterdir()} == expected
        and all(p.is_file() for p in classes.iterdir()),
        "Clases inesperadas.",
    )
    if fingerprint == BUILD_INPUT:
        check(
            _digest(classes.iterdir()) == BUILD_OUTPUT, "Compilación ECJ distinta de la referencia."
        )
    return cp


def prepare(home, host, run):
    private(safe(home))
    for sub in ("lib", "classes", "etc", "data", "home", "tmp", "cache"):
        safe(home / sub).mkdir(exist_ok=True)
    directory = safe(home / "data" / run)
    for sub in ("entrada", "pedidos", "acuse", "aceptados"):
        safe(directory / "canal" / sub).mkdir(parents=True, exist_ok=True)
    keyfile = safe(home / ("secreto-" + run + ".dpapi"))
    if not keyfile.exists():
        check(not (directory / "canal/avance.json").exists(), "Falta la clave del ejercicio.")
        save(
            keyfile,
            dict(
                server=secrets.token_urlsafe(44),
                monitor=secrets.token_urlsafe(34),
                channel=secrets.token_hex(32),
            ),
        )
    keys = saved(keyfile)
    client = saved(home / "cliente.dpapi")
    _config(home, host, run, client, keys)
    java, env = servidor._java(home)
    env["YAMCS_DATA_DIR"] = str(directory)
    check(
        Path(java[0]).resolve() == HOME / "bin/java.exe",
        "Falta Java privado en la unidad del proyecto.",
    )
    cp = _classpath(home, java, env)
    payload = compact(dict(channel=keys["channel"], server=keys["server"], client=client["key"]))
    return keys, java, env, "classes;" + cp, payload


def _channel_id():
    """Identificador local y efímero de canales Netty. No consulta interfaces del equipo."""
    return "-Dio.netty.machineId=" + (b"\x02" + secrets.token_bytes(7)).hex(":")


def launch(home, host, java, env, cp, payload):
    with socket.socket() as probe:
        probe.bind((host, PORT))
    for name in ("listo", "detener"):
        safe(home / name).unlink(missing_ok=True)
    local = []
    if host in (VALIDATION, CAMPUS):
        # Sólo en esta JVM. Los dos extremos de la sesión ya usan IP literales.
        names = safe(home / "etc" / "hosts")
        write(names, b"127.0.0.1 localhost\n")
        local = [_channel_id(), f"-Djdk.net.hosts.file={names}"]
    args = [
        *java,
        *local,
        "-Djava.security.manager",
        f"-Djava.security.policy=={(home / 'etc/servidor.policy').as_uri()}",
        "-Djava.util.logging.manager=org.yamcs.logging.YamcsLogManager",
        "-Djava.util.prefs.PreferencesFactory=Preferencias",
        f"-Djava.library.path={home / 'lib'}",
        "-cp",
        cp,
        "Centro",
    ]
    with safe(home / "yamcs.log").open("ab") as log:
        child = subprocess.Popen(
            args,
            env=env,
            cwd=home,
            stdin=subprocess.PIPE,
            stdout=log,
            stderr=subprocess.STDOUT,
            creationflags=subprocess.CREATE_NO_WINDOW | subprocess.CREATE_NEW_PROCESS_GROUP,
        )
    # Conducto anónimo de un solo uso. Sin argumentos, variables de entorno ni YAML con secretos.
    with child.stdin:
        child.stdin.write(payload)
    for _ in range(300):
        if child.poll() is not None:
            break
        if (home / "listo").exists() and (home / "listo").read_text() == str(child.pid):
            return child
        time.sleep(0.2)
    if child.poll() is None:
        write(home / "detener", str(child.pid).encode())
    raise RuntimeError("Yamcs no confirmó el inicio. Revisá el registro privado del ejercicio.")
