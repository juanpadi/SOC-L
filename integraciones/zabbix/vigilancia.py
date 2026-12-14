"""Comprobaciones permitidas y condiciones de infraestructura de SOCL-Lab."""

INFRA = "SOCL-infra"
WATCH = {
    "agent.ping": "Agente del laboratorio",
    "system.cpu.util[,idle]": "CPU libre",
    "vm.memory.size[available]": "Memoria disponible",
    "vfs.fs.size[/,pfree]": "Espacio libre en el volumen Linux",
    "proc.num[postgres]": "Procesos PostgreSQL",
    "proc.num[filebeat]": "Filebeat",
    "proc.num[wazuh-analysisd]": "Wazuh · análisis",
    # Nombre comm de Linux de 15 caracteres.
    "proc.num[wazuh-logcollec]": "Wazuh · lectura de registros",
    "net.tcp.listen[10051]": "Zabbix Server",
    "net.tcp.listen[18081]": "Zabbix frontend",
    "net.tcp.listen[55000]": "Wazuh API",
    "net.tcp.listen[18443]": "Wazuh Dashboard",
    "net.tcp.listen[9200]": "Wazuh Indexer",
    "socl.yamcs": "Yamcs Mission Control Server",
    "socl.keycloak": "Keycloak · disponibilidad (1 listo, 0 no disponible, 2 sin datos)",
    "socl.entrada": "SOCL · publicación del observador",
    "socl.monitor": "Colector local de Zabbix",
    "socl.puente": "Puente de observación",
    "socl.wazuh": "Wazuh · consulta de extremo a extremo",
    "socl.demora": "Antigüedad de la última muestra vista en Linux, en segundos",
}


def agent_lines():
    lines = [
        f"UserParameter={key},/usr/bin/python3 -IB /opt/socl/zabbix/sonda_identidad.py {key}"
        for key in WATCH
        if key.startswith("socl.")
    ]
    lines += [f"AllowKey={key}" for key in WATCH]
    lines.append("DenyKey=*")
    return "\n".join(lines)


def rules():
    def ref(key):
        return f"/{INFRA}/{key}"

    def recent(key):
        return f"nodata({ref(key)},60s)=0"

    def live(key):
        return f"{recent(key)} and last({ref(key)})>0"

    def stable(key, condition, n=3):
        # Tres valores recientes. Tras un silencio, esperar observaciones nuevas.
        return f"count({ref(key)},{n * 10 + 10}s)>={n} and max({ref(key)},#{n}){condition}"

    agent = recent("agent.ping")
    collector = f"{agent} and {live('socl.monitor')}"
    bridge = f"{collector} and {live('socl.puente')}"
    indexer = live("net.tcp.listen[9200]")
    manager = f"{live('proc.num[wazuh-analysisd]')} and {live('proc.num[wazuh-logcollec]')}"
    services = f"{indexer} and {manager} and {live('proc.num[filebeat]')}"
    for key, name in WATCH.items():
        label = f"Infraestructura · {name} sin disponibilidad"
        if key == "agent.ping":
            yield label, 3, f"nodata({ref(key)},60s)=1"
            continue
        resources = {
            "system.cpu.util[,idle]": ("CPU libre por debajo de 5 %", "<5"),
            "vm.memory.size[available]": ("Memoria disponible menor de 512 MiB", "<536870912"),
            "vfs.fs.size[/,pfree]": ("Menos del 10 % libre en Linux", "<10"),
        }
        if key in resources:
            label, condition = resources[key]
            yield "Infraestructura · " + label, 2, f"{agent} and {stable(key, condition, 6)}"
            continue
        if key in {"socl.entrada", "socl.demora"}:
            # El aviso de 60 s sin publicaciones está en la plantilla de telemetría.
            continue
        gate = agent
        if key in ("socl.yamcs", "socl.keycloak"):
            gate = bridge
            service = "Keycloak" if key == "socl.keycloak" else "Yamcs"
            if key == "socl.keycloak":
                label = "Infraestructura · Keycloak no está listo"
            yield (
                "Infraestructura · falta la sonda de " + service,
                2,
                f"{gate} and (nodata({ref(key)},60s)=1 or last({ref(key)})=2)",
            )
        elif key == "socl.puente":
            gate = collector
        elif key == "net.tcp.listen[18443]":
            gate += f" and {indexer}"
        elif key == "net.tcp.listen[55000]":
            gate += f" and {manager}"
        elif key == "socl.wazuh":
            gate += (
                f" and {services} and {live('net.tcp.listen[55000]')}"
                f" and {live('net.tcp.listen[18443]')}"
            )
            yield (
                "Infraestructura · falta el diagnóstico de Wazuh",
                2,
                f"{gate} and (nodata({ref(key)},60s)=1 or last({ref(key)})=2)",
            )
        expr = stable(key, "=0")
        if key in ("socl.monitor", "socl.puente"):
            expr = f"(nodata({ref(key)},60s)=1 or ({expr}))"
        yield label, 3, f"{gate} and {expr}"


def sync_rules(api, hostid):
    existing = {
        t["description"]: t
        for t in api(
            "trigger.get",
            hostids=[hostid],
            output=["description", "expression", "priority"],
            expandExpression=True,
        )
    }
    for title, level, expr in rules():
        item = existing.get(title)
        if not item:
            api(
                "trigger.create",
                description=title,
                expression=expr,
                priority=level,
                tags=[{"tag": "dominio", "value": "infraestructura"}],
            )
        elif item["expression"] != expr or int(item["priority"]) != level:
            api("trigger.update", triggerid=item["triggerid"], expression=expr, priority=level)
