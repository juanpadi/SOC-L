"""Servicios de prueba sobre una copia autenticada, con destinos de escucha separados."""

import hashlib
import http.client
import json
import shutil
import socket
import subprocess
import time
from contextlib import closing, contextmanager
from urllib.parse import urlencode

from integraciones import identidad as kc
from integraciones.yamcs import servidor as yamcs
from socl.__main__ import verified
from socl.archive import Archive
from socl.mission import Mission

from . import linux, paquete
from .captura import KC, YAM

IDP = "127.0.0.5"
READER = "127.0.0.6"


def _require(ok, what):
    if not ok:
        raise ValueError(what)


def _missions(root, metadata):
    results = []
    for path, expected in metadata["missions"].items():
        paquete._check_name(path)
        folder = paquete.safe(root / path)
        before = verified(folder)
        _require(
            expected
            == {
                "t": before["t"],
                "tm": before["heads"]["tm"][0],
                "events": before["heads"]["events"][0],
            },
            "No coinciden los contadores restaurados.",
        )
        with closing(Mission(Archive(folder))) as m:
            state = m.store.read()
            _require(
                state["rate"] == 0
                and state["heads"]["tm"] == before["heads"]["tm"]
                and state["t"] == before["t"],
                "No se conservó la TM.",
            )
            _require(m.view()["counts"]["tm"] == expected["tm"], "Vista restaurada inconsistente.")
            m.store.verify()
            results.append(expected["tm"])
    return results


def _request(port, path, form=None, auth=None):
    headers = {}
    body = None
    if form:
        body = urlencode(form)
        headers["Content-Type"] = "application/x-www-form-urlencoded"
    if auth:
        headers["Authorization"] = "Bearer " + auth
    with closing(http.client.HTTPConnection(IDP, port, timeout=6)) as c:
        c.request("POST" if form else "GET", path, body, headers)
        resp = c.getresponse()
        if resp.status != 200:
            raise OSError(f"Respuesta {resp.status} del proveedor restaurado.")
        return json.loads(resp.read())


@contextmanager
def _provider(root):
    folder = root / "identidad"
    home = folder / KC
    _require((home / "data/h2/keycloakdb.mv.db").is_file(), "Falta H2.")
    for port in (18082, 19082):
        with socket.socket() as probe:
            probe.bind((IDP, port))
    for sub in ("lib", "providers", "themes"):
        if not (home / sub).exists():
            shutil.copytree(kc.safe(kc.KC / sub), home / sub)
    (folder / "tmp").mkdir()
    (folder / "classes").mkdir()
    shutil.copyfile(
        kc.safe(kc.BASE / "classes/Proveedor.class"), folder / "classes/Proveedor.class"
    )
    # La JVM se toma del entorno instalado. Todo el estado, incluidos tmp, H2
    # y las librerías de Quarkus, pertenece al árbol descartable.
    args = kc._java()
    args = [args[0], *(a.replace(str(kc.BASE), str(folder)) for a in args[1:])]
    args.extend(
        [
            "Proveedor",
            "start",
            "--optimized",
            "--cache=local",
            "--http-enabled=true",
            "--hostname=http://" + IDP + ":18082",
            "--http-host=" + IDP,
            "--http-port=18082",
            "--http-management-host=" + IDP,
            "--http-management-port=19082",
            "--log=console",
        ]
    )
    env = kc._env()
    for k in ("TEMP", "TMP", "TMPDIR", "HOME", "USERPROFILE", "APPDATA", "LOCALAPPDATA"):
        env[k] = str(folder / "tmp")
    with (
        (folder / "prueba.log").open("xb") as log,
        subprocess.Popen(
            args,
            cwd=folder,
            env=env,
            stdout=log,
            stderr=subprocess.STDOUT,
            stdin=subprocess.DEVNULL,
            creationflags=subprocess.CREATE_NO_WINDOW,
        ) as child,
    ):
        try:
            limit = time.monotonic() + 80
            while child.poll() is None and time.monotonic() < limit:
                try:
                    if _request(19082, "/health/ready").get("status") == "UP":
                        break
                except (OSError, http.client.HTTPException):
                    pass
                time.sleep(0.4)
            else:
                raise RuntimeError("No inició el Keycloak descartable.")
            issuer = f"http://{IDP}:18082/realms/socl"
            discovery = _request(18082, "/realms/socl/.well-known/openid-configuration")
            _require(
                child.poll() is None and discovery["issuer"] == issuer, "Emisor de ensayo inválido."
            )
            key = (folder / "gestion.key").read_text(encoding="ascii").strip()
            token = _request(
                18082,
                "/realms/socl/protocol/openid-connect/token",
                dict(client_id="socl-gestion", client_secret=key, grant_type="client_credentials"),
            )["access_token"]

            def get(path):
                return _request(18082, "/admin/realms/socl" + path, auth=token)

            realm = get("")
            clients = {i["clientId"] for i in get("/clients")}
            required = {"socl", "yamcs", "socl-wazuh", "http://127.0.0.3:18081/index_sso.php"}
            _require(
                required <= clients
                and realm["browserFlow"] == "socl-mfa"
                and realm["eventsEnabled"],
                "Faltan clientes, MFA o eventos en la restauración.",
            )
            groups = {g["name"] for g in get("/groups")}
            _require(
                {
                    "socl-operador",
                    "socl-observador",
                    "yamcs-lectura",
                    "wazuh-lectura",
                    "zabbix-lectura",
                }
                <= groups,
                "Faltan grupos de acceso.",
            )
            _require(get("/users/count") >= 1, "No se restauraron identidades.")
            yield dict(clients=len(required), mfa=True, users_present=True, events=True)
        finally:
            (folder / "detener").touch()
            try:
                child.wait(timeout=25)
            except subprocess.TimeoutExpired:
                child.terminate()
                child.wait(timeout=8)


def _yamcs(root, total):
    home = paquete.safe(root / YAM)
    # El lanzador oficial de SOCL admite un segundo puerto para ensayos.
    # Este comando es un proceso distinto del servidor en operación.
    old = yamcs.BASE, yamcs.HOST
    yamcs.BASE, yamcs.HOST = home.parent, READER
    try:
        for folder in ("tmp", "cache", "home", "entrada"):
            (home / folder).mkdir(exist_ok=True)
        yamcs._check_install(home)
        inventory = home / "instalado.json"
        checks = json.loads(inventory.read_bytes())
        for rel in ("etc/yamcs.yaml", "etc/servidor.policy", "etc/security.yaml"):
            path = home / rel
            data = (
                path.read_bytes()
                .replace(b"port: 18090", b"port: 18091")
                .replace(b"localhost:18090", b"localhost:18091")
                .replace(b"127.0.0.2", READER.encode())
                .replace(b"127.0.0.4", IDP.encode())
            )
            path.write_bytes(data)
            checks[rel] = hashlib.sha256(data).hexdigest()
        inventory.write_text(json.dumps(checks), encoding="ascii")
        _require(yamcs._url(home) == "http://127.0.0.6:18091", "Destino de ensayo inválido.")
        yamcs.iniciar(home)
        try:
            _require(
                yamcs.estado(home)["last_seq"] == total, "Última secuencia restaurada incorrecta."
            )
            _require(
                yamcs.api("/api/mdb/socl/commands?limit=1", home)["totalSize"] == 0,
                "El consumidor tiene mandos.",
            )
            profile = yamcs.api("/api/user", home)
            _require(
                not profile["superuser"]
                and all(
                    p["type"] in {"ReadPacket", "ReadParameter"}
                    for p in profile["objectPrivileges"]
                ),
                "Permisos de lectura inválidos.",
            )
            data = {"last_seq": total, "commands": 0, "read_only": True}
            if total == 180:
                from integraciones.yamcs.servidor.aceptacion import observar

                data["sha256"] = observar(home)["sha256"]
            return data
        finally:
            yamcs.detener(home)
    finally:
        yamcs.BASE, yamcs.HOST = old


def run(name, *, phrase=None, part="todo"):
    start = time.monotonic()

    def elapsed():
        return round(time.monotonic() - start, 3)

    with paquete.temp() as work:
        root = work / "copia"
        index = paquete.open_backup(paquete.named("copias", name), root, phrase)
        meta = index["metadata"]
        _require(
            meta["kind"] == "fria" and meta["keycloak"] == KC,
            "Versiones del ensayo no coincidentes.",
        )
        report = {"unpack_seconds": elapsed()}
        if part in ("todo", "windows"):
            report["missions_tm"] = _missions(root, meta)
            report["missions_ready"] = elapsed()
            with _provider(root) as idp:
                report["keycloak"] = idp
                report["keycloak_ready"] = elapsed()
                report["yamcs"] = _yamcs(root, meta["missions"]["escenarios/etapa4"]["tm"])
                report["yamcs_checked"] = elapsed()
        if part in ("todo", "linux"):
            report["linux"] = linux.restaurar(
                root / "linux.tar.gz", index["files"]["linux.tar.gz"]["sha256"]
            )
        report["elapsed"] = elapsed()
        print(json.dumps(report, ensure_ascii=False, indent=2))
        return report
