"""Aprovisionamiento y validación de las consultas nativas en la copia aislada."""

import json
import os
import subprocess
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

# Se carga en el intérprete del gestor antes de arrancarlo en la copia.
RBAC = """
from wazuh.rbac.orm import PoliciesManager, RolesManager, RolesPoliciesManager, RulesManager, RolesRulesManager
name="socl_escenario_lectura"
def check(result):
    if result is not True:
        raise RuntimeError("No se asignó la política local.")
with RolesManager() as roles:
    check(roles.add_role(name))
    ident=roles.get_role(name)["id"]
with RulesManager() as rules:
    check(rules.add_rule(name,{"FIND":{"backend_roles":name}}))
    rule=rules.get_rule_by_name(name)["id"]
with RolesRulesManager() as rel:
    check(rel.add_rule_to_role(rule,ident))
specs=(
    (["agent:read", "syscheck:read"], ["agent:id:000","agent:id:001"]),
    (["group:read"], ["group:id:default"]),
    (["cluster:status","manager:read"],["*:*:*"]),
    (["cluster:read"], ["node:id:*"]),
)
for n,(actions,resources) in enumerate(specs):
    key=name+"_"+str(n)
    with PoliciesManager() as policies:
        check(policies.add_policy(key,dict(actions=actions,resources=resources,effect="allow")))
        policy=policies.get_policy(key)["id"]
    with RolesPoliciesManager() as rel:
        check(rel.add_policy_to_role(ident,policy))
"""


def preparar(lab):
    import aula_privada as a
    import continuidad_privada as iso

    iso.require(os.getpid() == 1 and os.geteuid() == 0)
    iso.require(Path("/etc/socl/entorno").read_text().strip() == "SOCL-Lab-v1")
    iso.require(not Path("/run/systemd/private").exists())
    lab.clients = []
    started = time.monotonic()
    times = {}

    def zabbix():
        # Se modifica únicamente la configuración copiada en el namespace.
        cfg = Path("/etc/zabbix/zabbix_server.conf")
        iso.require(cfg.is_file() and not cfg.is_symlink())
        with cfg.open("a") as file:
            file.write("\nAllowSoftwareUpdateCheck=0\n")
        if getattr(lab, "startup", None):
            iso.require(not a.CYBER)
            lab.startup.zabbix(iso, lab.provisionar)
        else:
            iso.zabbix()
        times["zabbix_s"] = round(time.monotonic() - started, 3)
        lab.configure_probe()
        times["sonda_s"] = round(time.monotonic() - started, 3)

    a.stage("supervision_de_tierra")
    with ThreadPoolExecutor(max_workers=2) as pool:
        frontend = pool.submit(zabbix)
        if a.CYBER:
            a.stage("permisos_de_consulta")
            iso.run("/var/ossec/framework/python/bin/python3", "-B", "-c", RBAC)
            # El gestor oficial continúa comprobando demonios después de
            # empezar a escuchar. No se publica nada hasta recibir su éxito,
            # el alta del agente, la pasada FIM y la medición de Zabbix.
            manager = pool.submit(a.setup_manager)
            while not manager.done():
                if b"192.0.2.1:1514" in iso.run("ss", "-ltnH", "sport", "=", "1514"):
                    break
                time.sleep(0.2)
            if manager.done():
                manager.result()
            # Los recursos autorizados en RBAC tienen que corresponder a este ejercicio.
            keys = Path("/var/ossec/etc/client.keys").read_text().splitlines()
            iso.require(
                [line.split()[:2] for line in keys if line.strip()] == [["001", "terminal-aula"]]
            )
            times["escucha_s"] = round(time.monotonic() - started, 3)
            for daemon in ("wazuh-agentd", "wazuh-syscheckd"):
                lab.clients.append(iso.start(*lab.sandbox, "/var/ossec/bin/" + daemon, "-f"))
            manager.result()
            times["manager_s"] = round(time.monotonic() - started, 3)
        frontend.result()
    times["startup_parallel_s"] = round(time.monotonic() - started, 3)
    lab.start_times = times


def profile(lab):
    """Sólo PID del namespace y datos de la copia. Se solicita durante el ensayo."""
    import continuidad_privada as iso

    iso.require(os.getpid() == 1 and os.geteuid() == 0)
    times = dict(getattr(lab, "start_times", {}))
    ticks = 0
    for status in Path("/proc").glob("[0-9]*/stat"):
        try:
            # El nombre del ejecutable puede contener espacios o paréntesis.
            fields = status.read_text().rsplit(")", 1)[1].split()
            ticks += sum(int(n) for n in fields[11:15])
        except (OSError, UnicodeError, ValueError, IndexError):
            pass
    times["cpu_namespace_s"] = round(ticks / os.sysconf("SC_CLK_TCK"), 2)
    dirs = {}
    for name, path in (
        ("postgres", "/var/lib/postgresql"),
        ("ossec", "/var/ossec/queue"),
        ("alertas", "/var/ossec/logs/alerts"),
        ("indice", "/var/lib/indice-aula"),
    ):
        if Path(path).is_dir():
            try:
                dirs[name] = int(iso.run("du", "-skx", path).split()[0])
            except (OSError, subprocess.SubprocessError, ValueError, IndexError):
                dirs[name] = None
    times["datos_kib"] = dirs
    return times


def check(ok):
    if not ok:
        raise PermissionError()


def request_data(body):
    try:
        check(0 < len(body) <= 65536)
        doc = json.loads(body)
        check(type(doc) is dict)
        return doc
    except (ValueError, UnicodeError, RecursionError):
        raise PermissionError() from None


def alert_query(index, body):
    """Contadores de la ficha de agente. Sin otro índice, escrituras ni scripts."""
    doc = request_data(body)
    check(set(doc) == {"index", "body"} and doc["index"] == index)
    data = doc["body"]
    check(type(data) is dict and "query" in data and set(data) <= {"query", "aggs", "size", "sort"})
    check(type(data["query"]) is dict and type(data.get("aggs", {})) is dict)
    check(type(data.get("size", 0)) is int and 0 <= data.get("size", 0) <= 5)
    check("aggs" in data or data.get("size") == 5)
    data.setdefault("size", 0)

    def validate(row, level):
        check(level < 24)
        if isinstance(row, dict):
            for key, value in row.items():
                check(
                    not key.lower().lstrip("_").startswith("script")
                    and not key.lower().endswith("_script")
                    and key not in ("index", "lookup", "path", "runtime_mappings")
                )
                validate(value, level + 1)
        elif isinstance(row, list):
            for value in row:
                validate(value, level + 1)

    validate(data, 0)
    return json.dumps(doc, allow_nan=False).encode()


def manager_query(route, body):
    """El complemento envía lecturas mediante POST. Se comprueba también su método interior."""
    value = request_data(body)
    if route == "/api/login":
        check(set(value) <= {"idHost", "force"} and value.get("idHost") == "default")
        check(type(value.get("force", False)) is bool)
    elif route == "/api/check-api":
        # La aplicación envía metadatos del servidor. Sólo se verifica el gestor
        # predefinido en el servidor, descartando cualquier dato del cliente.
        check(value.get("id") == "default" and type(value.get("forceRefresh", False)) is bool)
        check(
            set(value)
            <= {
                "id",
                "url",
                "port",
                "username",
                "forceRefresh",
                "cluster_info",
                "run_as",
                "allow_run_as",
            }
        )
        value = {"id": "default", "forceRefresh": value.get("forceRefresh", False)}
    elif route == "/api/check-stored-api":
        check(set(value) <= {"id", "idChanged"} and value.get("id") == "default")
        check("idChanged" not in value or value["idChanged"] in ("default", "true", "false"))
    else:
        check(route == "/api/request")
        check(
            set(value) == {"id", "method", "path", "body"}
            and value["id"] == "default"
            and value["method"] == "GET"
        )
        path = value["path"]
        check(isinstance(path, str) and path in READ)
        data = value["body"] if value["body"] is not None else {}
        check(type(data) is dict and not set(data) - {"params", "headers", "body", "idHost"})
        check(data.get("idHost", "default") == "default")
        check(data.get("headers") in (None, {}) and data.get("body") in (None, {}))
        params = data.get("params") or {}
        check(type(params) is dict and set(params) <= FILTERS)
        for item in params.values():
            check(type(item) in (int, float, str, bool, list, type(None)))
            if type(item) is list:
                check(all(type(x) in (int, str, bool) for x in item))
        value["body"] = {"params": params}
    return json.dumps(value, allow_nan=False).encode()


READ = {
    "/",
    "/ping",
    "/manager/info",
    "/manager/status",
    "/cluster/status",
    "/cluster/local/info",
    "/cluster/nodes",
    "/agents",
    "/agents/stats/distinct",
    "/agents/summary/status",
    "/agents/summary/os",
    "/agents/summary",
    "/agents/stats/agents",
    "/agents/stats/summary",
    "/agents/000",
    "/agents/001",
    "/groups",
    "/groups/default/agents",
    "/security/users/me/policies",
    "/security/users/me",
    "/syscheck/001",
    "/syscheck/001/last_scan",
}
FILTERS = {
    "select",
    "limit",
    "offset",
    "sort",
    "search",
    "q",
    "distinct",
    "status",
    "group",
    "name",
    "os.platform",
    "older_than",
    "ip",
    "version",
    "os.name",
    "agents_list",
    "fields",
    "pretty",
    "wait_for_complete",
    "nodes_list",
    "agent_list",
    "hash",
    "file",
    "type",
    "summary",
    "nested",
}
