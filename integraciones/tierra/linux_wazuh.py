"""Acceso visual opcional al gestor de la copia. Sólo se activa bajo demanda."""

import base64
import hashlib
import http.client
import json
import os
import re
import secrets
import shutil
import ssl
import subprocess
import threading
import time
from datetime import datetime
from http.cookies import SimpleCookie
from pathlib import Path

import continuidad_privada as iso
from control import SECRETO, local

ROLE = "socl_escenario_lectura"
LOG = Path("/var/ossec/logs/alerts/alerts.json")
DATA = Path("/var/lib/indice-aula")
ACCOUNT_INFO = {
    "endpoint": "transport.request",
    "data": {"path": "/_plugins/_security/api/account"},
}


def admin(path, verb="GET", data=None):
    return local(path, verb, data, usuario="admin-cert")


def connection(port):
    ctx = ssl.create_default_context(cafile=str(SECRETO / "root-ca.pem"))
    return http.client.HTTPSConnection("127.0.0.1", port, context=ctx, timeout=10)


def event(raw):
    """Únicamente registros nacidos en esta copia y pertinentes a la estación."""
    item = json.loads(raw)
    rule = item["rule"]
    rid = int(rule["id"])
    data = item.get("data", {})
    check = item.get("syscheck", {})
    agent = item["agent"]
    if not (
        (110741 <= rid <= 110752 and data.get("socl_stream") == "socl.ground.v7")
        or (rid == 110725 and data.get("idp_realm") == "aula")
        or (
            rid in (550, 553, 554)
            and agent["name"] == "terminal-aula"
            and check.get("path")
            in ("/srv/estacion/presentacion.txt", "/srv/estacion/novedad-aula.txt")
        )
    ):
        return None

    def keep(row, names):
        return {key: row[key] for key in names if key in row}

    return dict(
        manager=keep(item.get("manager", {}), ["name"]),
        location=item.get("location", "") if check else "aula",
        decoder=keep(item.get("decoder", {}), ["name"]),
        timestamp=datetime.fromisoformat(item["timestamp"]).isoformat(),
        id=item["id"],
        agent=keep(agent, ["id", "name", "ip"]),
        rule={
            **keep(rule, ["id", "description", "level", "groups", "pci_dss"]),
            "mitre": keep(rule.get("mitre", {}), ["technique"]),
        },
        data=keep(
            data, ["accion", "operacion", "idp_action", "idp_realm", "socl_stream", "event_id"]
        ),
        syscheck=keep(check, ["path", "sha256_after", "sha256_before", "event", "uname_after"]),
    )


def allowed(method, path):
    """Recursos y consultas de las vistas de investigación bajo el permiso del lector."""
    target = path.partition("?")[0]
    if (
        method not in ("GET", "POST")
        or not target.startswith("/")
        or any(x in target for x in ("//", "..", "\\", "%", "#"))
    ):
        return False
    if method == "GET" and (
        target
        in (
            "/app/discover",
            "/app/threat-hunting",
            "/app/file-integrity-monitoring",
            "/app/endpoints-summary",
            "/app/endpoint-summary",
            "/app/wz-home",
            "/elastic/security/current-platform",
            "/api/setup",
            "/hosts/apis",
            "/utils/configuration",
            "/indexer/sampledata/security",
            "/indexer/sampledata/auditing-policy-monitoring",
            "/indexer/sampledata/threat-detection",
            "/api/saved_objects/index-pattern/wazuh-monitoring-*",
            "/api/saved_objects/index-pattern/wazuh-statistics-*",
            "/api/saved_objects/index-pattern/wazuh-states-inventory-system-*",
            "/api/saved_objects/index-pattern/wazuh-states-inventory-hardware-*",
            "/api/saved_objects/index-pattern/wazuh-states-vulnerabilities-*",
            "/app/data-explorer/discover/",
            "/bootstrap.js",
            "/favicon.ico",
            "/api/status",
            "/api/authtype",
            "/api/logos",
            "/api/v1/auth/authinfo",
            "/api/v1/auth/dashboardsinfo",
            "/api/v1/auth/type",
            "/api/v1/configuration/account",
            "/api/v1/restapiinfo",
            "/api/v1/configuration/tenancy/config",
            "/api/opensearch-dashboards/settings",
            "/api/opensearch-dashboards/scripts/languages",
            "/api/opensearch-dashboards/settings/defaultIndex",
            "/api/enhancements",
            "/api/workspaces",
            "/api/home/hits_status",
            "/api/appconfig",
            "/api/saved_objects/_find",
            "/internal/saved_objects/_find",
            "/api/index_patterns/_fields_for_time_pattern",
            "/api/index_patterns/_fields_for_wildcard",
        )
        or re.fullmatch(
            r"/(?:[0-9]{1,10}/)?(?:bundles|ui|built_assets|plugins|node_modules|favicons|translations)/[A-Za-z0-9@_./+~-]+",
            target,
        )
        or re.fullmatch(
            r"/(?:api|internal)/saved_objects/(?:index-pattern|config|search|data-source)/[\w.-]+",
            target,
        )
    ):
        return True
    return (
        target
        in (
            "/api/core/capabilities",
            "/api/saved_objects/_bulk_get",
            "/internal/saved_objects/_bulk_get",
            "/internal/_msearch",
            "/internal/bsearch",
            "/api/ui_metric/report",
        )
        or bool(
            re.fullmatch(
                r"/internal/search/(?:opensearch|opensearch-with-long-numerals|es|opensearch_async|opensearch-batched|opensearch_batch)(?:/[\w-]+)?",
                target,
            )
        )
        or bool(
            re.fullmatch(
                r"/api/opensearch-dashboards/suggestions/values/wazuh-alerts-4\.x-aula-[0-9a-f]{16}",
                target,
            )
        )
    )


class Panel:
    def __init__(self, since):
        self.since = since
        self.index = "wazuh-alerts-4.x-aula-" + secrets.token_hex(8)
        self.optional = {
            "wazuh-states-" + name + "-aula-" + self.index.rsplit("-", 1)[1]: fields
            for name, fields in {
                "inventory-system": ("host.hostname", "host.os.name", "host.os.version"),
                "inventory-hardware": ("host.cpu.name", "host.serial_number", "host.memory.total"),
                "vulnerabilities": (
                    "package.name",
                    "package.version",
                    "vulnerability.id",
                    "vulnerability.severity",
                ),
            }.items()
        }
        self.users = {}
        self.sessions = {}
        self.phase = "indexer"
        self.published = 0
        self.controls = []
        self.started = time.monotonic()
        self.timings = {}
        self.offset = 0
        self.inode = None
        self.pulse = 0
        self.error = None
        threading.Thread(target=self.worker, daemon=True).start()

    def ready(self):
        return bool(self.pulse and time.monotonic() - self.pulse < 22 and not self.error)

    def status(self):
        return dict(
            ready=self.ready(),
            phase=self.phase,
            error=self.error,
            documents=self.published,
            controles=list(getattr(self, "controls", ())),
            hitos_s=dict(getattr(self, "timings", {})),
        )

    def prepare(self, home, proc):
        import bcrypt
        import yaml

        iso.require(os.getpid() == 1 and os.geteuid() == 0)
        self.phase = "politica"
        security = Path("/etc/wazuh-indexer/opensearch-security")
        private = Path("/root/seguridad-aula")
        shutil.copytree(security, private)
        private.chmod(0o700)

        def read(name):
            return yaml.safe_load((private / name).read_text())

        def save(name, data):
            (private / name).write_text(yaml.safe_dump(data))

        users = read("internal_users.yml")
        users = {name: users[name] for name in ("_meta", "admin", "kibanaserver")}
        roles = read("roles.yml")
        mappings = read("roles_mapping.yml")
        self.writer = "socl_publicador_" + secrets.token_hex(6)
        self.key = secrets.token_urlsafe(36) + "a4!Q"

        def add(name, password, role):
            users[name] = {
                "hash": bcrypt.hashpw(password.encode(), bcrypt.gensalt(12)).decode(),
                "reserved": True,
                "backend_roles": [role],
            }

        add(self.writer, self.key, self.writer)
        self.readers = {}
        for _ in range(17):
            name = "s" + secrets.token_hex(8)
            secret = secrets.token_urlsafe(34) + "w2B!"
            add(name, secret, ROLE)
            self.readers[name] = secret
        save("internal_users.yml", users)
        roles[ROLE] = {
            "cluster_permissions": [
                "cluster_composite_ops_ro",
                "cluster:monitor/main",
                "cluster:monitor/health",
            ],
            "index_permissions": [
                {
                    "index_patterns": [self.index, ".kibana*"],
                    "allowed_actions": ["read", "indices:admin/mappings/get", "indices:admin/get"],
                },
                {
                    # La ficha necesita metadatos de tres esquemas opcionales.
                    # Sin permisos sobre documentos. Los índices vacíos son de
                    # sólo lectura y no hay recolectores conectados a ellos.
                    "index_patterns": list(self.optional),
                    "allowed_actions": [
                        "indices:admin/mappings/get",
                        "indices:admin/get",
                        "indices:data/read/field_caps*",
                        "indices:data/read/search*",
                    ],
                    "dls": '{"match_none":{}}',
                },
                {
                    # El complemento consulta la existencia de estos nombres,
                    # sin permiso para leer sus documentos ni crear muestras.
                    "index_patterns": [
                        "wazuh-alerts-4.x-sample-" + category
                        for category in (
                            "security",
                            "auditing-policy-monitoring",
                            "threat-detection",
                        )
                    ],
                    "allowed_actions": ["indices:admin/exists", "indices:admin/get"],
                },
            ],
            "tenant_permissions": [
                {"tenant_patterns": ["global_tenant"], "allowed_actions": ["kibana_all_read"]}
            ],
        }
        roles[self.writer] = {
            "cluster_permissions": ["cluster:monitor/main", "indices:data/write/bulk*"],
            "index_permissions": [
                {
                    "index_patterns": [self.index],
                    "allowed_actions": [
                        "indices:data/write/index*",
                        "indices:admin/mapping/put",
                        "indices:data/write/bulk*",
                    ],
                }
            ],
        }
        for role in (ROLE, self.writer):
            mappings[role] = {"backend_roles": [role]}
        save("roles.yml", roles)
        save("roles_mapping.yml", mappings)
        iso.wait(lambda: iso.port(9200), proc, 130)
        self.phase = "permisos"
        iso.require((DATA / "nodes").is_dir())
        iso.run(
            "bash",
            home + "/plugins/opensearch-security/tools/securityadmin.sh",
            "-cd",
            private,
            "-icl",
            "-h",
            "127.0.0.1",
            "-p",
            "9200",
            "-cacert",
            SECRETO / "root-ca.pem",
            "-cert",
            SECRETO / "admin.pem",
            "-key",
            SECRETO / "admin-key.pem",
            env=dict(
                os.environ,
                JAVA_HOME=home + "/jdk",
                JAVA_OPTS="-Xmx256m -XX:ActiveProcessorCount=2",
                OPENSEARCH_CONF_DIR="/etc/wazuh-indexer",
            ),
        )

    def create_index(self):
        self.phase = "indice"
        fields = {
            "manager": {"properties": {"name": {"type": "keyword"}}},
            "location": {"type": "keyword"},
            "decoder": {"properties": {"name": {"type": "keyword"}}},
            "timestamp": {"type": "date"},
            "id": {"type": "keyword"},
            "agent": {
                "properties": {
                    "name": {"type": "keyword"},
                    "id": {"type": "keyword"},
                    "ip": {"type": "keyword"},
                }
            },
            "rule": {
                "properties": {
                    "id": {"type": "keyword"},
                    "description": {"type": "keyword"},
                    "level": {"type": "short"},
                    "groups": {"type": "keyword"},
                    "pci_dss": {"type": "keyword"},
                    "mitre": {"properties": {"technique": {"type": "keyword"}}},
                }
            },
            "data": {
                "properties": {
                    name: {"type": "keyword"}
                    for name in [
                        "accion",
                        "operacion",
                        "idp_action",
                        "idp_realm",
                        "socl_stream",
                        "event_id",
                    ]
                }
            },
            "syscheck": {
                "properties": {
                    name: {"type": "keyword"}
                    for name in ["path", "sha256_before", "sha256_after", "event", "uname_after"]
                }
            },
        }

        def labels(items, prefix=""):
            for key, value in items.items():
                current = prefix + key
                if "properties" in value:
                    yield from labels(value["properties"], current + ".")
                else:
                    actual = value["type"]
                    yield dict(
                        name=current,
                        type={"date": "date", "keyword": "string", "short": "number"}[actual],
                        esTypes=[actual],
                        searchable=True,
                        aggregatable=True,
                        readFromDocValues=True,
                    )

        self.fields = json.dumps(list(labels(fields)))
        # La validación oficial comprueba la plantilla mediante cat.templates.
        # Sólo coincide con el índice aleatorio que se crea en esta instancia.
        admin(
            "/_template/" + self.index,
            "PUT",
            {
                "index_patterns": [self.index],
                "mappings": {"dynamic": "strict", "properties": fields},
            },
        )
        admin(
            "/" + self.index,
            "PUT",
            {
                "settings": {"number_of_replicas": 0, "number_of_shards": 1},
                "mappings": {"dynamic": "strict", "properties": fields},
            },
        )

    def create_catalog(self, rows):
        # El helper general local() sólo retorna el estado HTTP de Dashboard.
        # Aquí se necesita inspeccionar cada resultado del lote.
        from control import claves

        iso.require(os.getpid() == 1 and os.geteuid() == 0)
        credential = base64.b64encode(("admin:" + claves()["admin"]).encode()).decode("ascii")
        client = connection(18443)
        try:
            client.request(
                "POST",
                "/api/saved_objects/_bulk_create?overwrite=true",
                json.dumps(rows),
                {
                    "Content-Type": "application/json",
                    "Authorization": "Basic " + credential,
                    "osd-xsrf": "socl",
                },
            )
            response = client.getresponse()
            iso.require(response.status == 200)
            raw = response.read(262145)
            iso.require(len(raw) <= 262144)
            return json.loads(raw)
        finally:
            client.close()

    def provision_patterns(self):
        # Un solo refresco de los seis objetos, mismos ID y atributos.
        # El endpoint de alta sólo se invoca en la red privada del arranque.
        catalog = {
            self.index: {"title": self.index, "timeFieldName": "timestamp", "fields": self.fields}
        }
        common = json.dumps(
            [row for row in json.loads(self.fields) if row["name"] in ("agent.id", "agent.name")]
        )
        for title in (
            "wazuh-monitoring-*",
            "wazuh-statistics-*",
            "wazuh-states-inventory-system-*",
            "wazuh-states-inventory-hardware-*",
            "wazuh-states-vulnerabilities-*",
        ):
            catalog[title] = {"title": title, "fields": common}
        result = self.create_catalog(
            [
                {"id": key, "type": "index-pattern", "attributes": attrs}
                for key, attrs in catalog.items()
            ]
        )
        # El HTTP 200 del lote es compatible con errores individuales.
        pending = dict(catalog)
        for item in result["saved_objects"]:
            iso.require(item.get("type") == "index-pattern" and not item.get("error"))
            iso.require(item.get("id") in pending)
            expected = pending.pop(item["id"])
            iso.require(
                all(item["attributes"].get(key) == value for key, value in expected.items())
            )
        iso.require(not pending)

    def mark(self, name):
        self.timings[name] = round(time.monotonic() - self.started, 3)

    def worker(self):
        proc = server = None
        try:
            home = "/usr/share/wazuh-indexer"
            iso.require(os.getpid() == 1 and os.geteuid() == 0)
            DATA.mkdir(mode=0o750)
            shutil.chown(DATA, "wazuh-indexer", "wazuh-indexer")
            proc = iso.start(
                home + "/bin/opensearch",
                "-Epath.data=" + str(DATA),
                owner="wazuh-indexer",
                cwd=home,
                OPENSEARCH_HOME=home,
                OPENSEARCH_PATH_CONF="/etc/wazuh-indexer",
                OPENSEARCH_JAVA_HOME=home + "/jdk",
                OPENSEARCH_JAVA_OPTS="-Xms512m -Xmx512m -XX:ActiveProcessorCount=2",
            )
            self.prepare(home, proc)
            self.mark("politica")
            self.phase = "salud"
            iso.wait(lambda: admin("/_cluster/health")["status"] in ("green", "yellow"), proc, 45)
            self.create_index()
            for key, fields in self.optional.items():
                admin(
                    "/" + key,
                    "PUT",
                    {
                        "settings": {
                            "number_of_replicas": 0,
                            "number_of_shards": 1,
                            "index.blocks.write": True,
                        },
                        "mappings": {
                            "dynamic": "strict",
                            "properties": {
                                name: {"type": "long" if name == "host.memory.total" else "keyword"}
                                for name in ("agent.id", "agent.name", *fields)
                            },
                        },
                    },
                )
                iso.require(admin("/" + key + "/_count")["count"] == 0)
            admin(
                "/socl-sin-acceso",
                "PUT",
                {"settings": {"number_of_replicas": 0, "number_of_shards": 1}},
            )
            self.mark("indice")
            self.phase = "tablero"
            import yaml

            config = Path("/usr/share/wazuh-dashboard/data/wazuh/config/wazuh.yml")
            values = yaml.safe_load(config.read_text())
            iso.require(values["hosts"][0]["default"]["run_as"] is True)
            values["pattern"] = self.index
            values["ip.selector"] = False
            values["wazuh.updates.disabled"] = True
            # El catálogo de campos es inmutable y se genera desde el mapping.
            # Evitar que la prueba de salud intente reescribirlo con el lector.
            values["checks.fields"] = False
            config.write_text(yaml.safe_dump(values))
            web = "/usr/share/wazuh-dashboard"
            server = iso.start(
                web + "/bin/opensearch-dashboards",
                owner="wazuh-dashboard",
                cwd=web,
                OPENSEARCH_DASHBOARDS_PATH_CONF="/etc/wazuh-dashboard",
                NODE_OPTIONS="--max-old-space-size=512",
            )
            iso.wait(lambda: local("/app/login", usuario=None, puerto=18443), server, 130)
            self.phase = "patron"
            self.mark("login")
            self.provision_patterns()
            self.mark("patrones")
            local(
                "/api/opensearch-dashboards/settings",
                "POST",
                {
                    "changes": {
                        "defaultIndex": self.index,
                        "timeline:max_buckets": 200000,
                        "metaFields": ["_source", "_index"],
                        "timepicker:timeDefaults": '{"from":"now-24h","to":"now"}',
                    }
                },
                "admin",
                puerto=18443,
            )
            self.phase = "alertas"
            self.poll()
            self.phase = "acceso"
            test = self.open("s" + secrets.token_hex(8), probe=True)
            self.phase = "discover"
            response = self.web(test["id"], "GET", "/app/discover", "", b"")
            iso.require(response["status"] == 200 and "text/html" in response["type"])
            self.sessions.pop(test["id"])
            self.mark("listo")
            self.phase = "listo"
            self.pulse = time.monotonic()
            while proc.poll() is None and server.poll() is None:
                self.poll()
                if time.monotonic() - self.pulse >= 9:
                    try:
                        local("/app/login", usuario=None, puerto=18443)
                        iso.require(
                            admin("/_cluster/health/" + self.index)["status"] in ("green", "yellow")
                        )
                    except (OSError, RuntimeError):
                        if not self.ready():
                            raise
                    else:
                        self.pulse = time.monotonic()
                time.sleep(0.8)
            self.error = "Servicio detenido"
        except Exception as error:
            http = re.search(r"HTTP ([0-9]{3})", str(error))
            self.error = "HTTP " + http[1] if http else type(error).__name__
        finally:
            # Si falla el visor, sólo se retiran sus hijos en este namespace.
            for child in (server, proc):
                if child is None or child.poll() is not None:
                    continue
                try:
                    child.terminate()
                    child.wait(timeout=10)
                except subprocess.TimeoutExpired:
                    child.kill()
                    child.wait()
                except ProcessLookupError:
                    pass

    def indexed(self, name, password, path, method="GET", doc=None):
        c = connection(9200)
        auth = base64.b64encode((name + ":" + password).encode()).decode("ascii")
        try:
            c.request(
                method,
                path,
                json.dumps(doc) if doc else None,
                {"Authorization": "Basic " + auth, "Content-Type": "application/json"},
            )
            response = c.getresponse()
            response.read(400000)
            return response.status
        finally:
            c.close()

    def poll(self):
        if not LOG.is_file():
            return
        with LOG.open("rb") as stream:
            if self.inode != LOG.stat().st_ino or self.offset > LOG.stat().st_size:
                self.inode = LOG.stat().st_ino
                self.offset = 0
            stream.seek(self.offset)
            for _ in range(160):
                line = stream.readline()
                if not line or not line.endswith(b"\n"):
                    break
                if len(line) < 65536:
                    doc = event(line)
                    if doc and float(doc["id"].split(".")[0]) >= self.since:
                        digest = hashlib.sha256(line).hexdigest()
                        status = self.indexed(
                            self.writer, self.key, "/" + self.index + "/_doc/" + digest, "PUT", doc
                        )
                        if status not in (200, 201):
                            self.phase = "ingesta_" + str(status)
                            raise RuntimeError("Alerta no indexada.")
                        if status == 201:
                            self.published += 1
                self.offset = stream.tell()

    def open(self, alias, probe=False):
        iso.require((self.ready() or probe) and len(self.sessions) < 64)
        if alias not in self.users:
            iso.require(self.readers)
            name, password = self.readers.popitem()
            if probe:
                self.phase = "permiso_indice"
            iso.require(self.indexed(name, password, "/" + self.index + "/_count") == 200)
            if probe:
                self.phase = "rechazo_otro"
            iso.require(self.indexed(name, password, "/socl-sin-acceso/_count") == 403)
            if probe:
                self.phase = "rechazo_escritura"
                # Sin upsert, ID ajeno al formato SHA-256 del publicador. Ni siquiera
                # un rol mal provisionado puede insertar o modificar un documento.
                iso.require(
                    self.indexed(
                        name,
                        password,
                        "/" + self.index + "/_update/control-sin-documento",
                        "POST",
                        {"doc": {"id": "verificacion-de-rechazo"}},
                    )
                    == 403
                )
                self.phase = "control_esquemas"
                for key in self.optional:
                    prefix = "/" + key
                    auth = {
                        "esquema": key.rsplit("-aula-", 1)[0],
                        "documentos": admin(prefix + "/_count")["count"],
                        "get": self.indexed(name, password, prefix + "/_doc/control-sin-documento"),
                        "update": self.indexed(
                            name,
                            password,
                            prefix + "/_update/control-sin-documento",
                            "POST",
                            {"doc": {"id": "verificacion-de-rechazo"}},
                        ),
                    }
                    self.controls.append(auth)
                    iso.require(auth["documentos"] == 0 and auth["get"] == auth["update"] == 403)
            self.users[alias] = (name, password)
        name, password = self.users[alias]
        sid = "w" + secrets.token_hex(24)
        self.sessions[sid] = {}
        if probe:
            self.phase = "login"
        result = self.web(
            sid,
            "POST",
            "/auth/login",
            "application/json",
            json.dumps({"username": name, "password": password}).encode(),
            login=True,
        )
        if probe:
            self.phase = "inicio_sesion_" + str(result["status"])
        iso.require(result["status"] == 200 and self.sessions[sid])
        return {
            "id": sid,
            "path": "/app/discover#/?_a=(index:'"
            + self.index
            + "',columns:!(rule.id,rule.description,agent.name,data.accion,syscheck.path))",
        }

    def web(self, sid, method, path, media, body, login=False):
        if not login:
            if method == "POST" and path in (
                "/api/login",
                "/api/request",
                "/api/check-stored-api",
                "/api/check-api",
            ):
                if not body:
                    raise PermissionError()
                from linux_proxy import manager_query

                body = manager_query(path, body)
                media = "application/json"
            elif method == "POST" and path == "/elastic/alerts":
                from linux_proxy import alert_query

                body = alert_query(self.index, body)
                media = "application/json"
            elif method == "POST" and path == "/api/ism/accountInfo":
                # El complemento usa una ruta genérica. Sólo se transmite la
                # consulta exacta de la cuenta lectora, nunca el cuerpo remoto.
                if len(body) > 256 or json.loads(body) != ACCOUNT_INFO:
                    raise PermissionError()
                media = "application/json"
                body = json.dumps(ACCOUNT_INFO).encode()
            elif (
                method == "GET"
                and path.startswith("/elastic/template/")
                and path == "/elastic/template/" + self.index
            ):
                pass
            elif not allowed(method, path):
                raise PermissionError()
        jar = self.sessions[sid]
        headers = {
            "osd-xsrf": "socl",
            "Content-Type": media or "application/octet-stream",
            "Accept-Encoding": "gzip",
            "Cookie": "; ".join(f"{k}={v}" for k, v in jar.items()),
        }
        c = connection(18443)
        try:
            c.request(method, path, body, headers)
            response = c.getresponse()
            raw = response.read(10000001)
            iso.require(len(raw) <= 10000000)
            for name, value in response.getheaders():
                if name.lower() == "set-cookie":
                    for key, m in SimpleCookie(value).items():
                        jar[key] = m.value
            extra = {
                k: v
                for k, v in response.getheaders()
                if k.lower()
                in (
                    "osd-name",
                    "osd-version",
                    "content-encoding",
                    "x-frame-options",
                    "content-security-policy",
                )
            }
            return {
                "status": response.status,
                "body": base64.b64encode(raw).decode("ascii"),
                "type": response.getheader("Content-Type") or "application/octet-stream",
                "location": response.getheader("Location") or "",
                "headers": extra,
            }
        finally:
            c.close()
