"""Escenarios aislados de infraestructura. No para procesos ni escribe en hosts operativos."""

import json
import os
import re
import secrets
import socket
import sys
import time
from pathlib import Path


def probar():
    if os.geteuid() != 0 or Path("/etc/socl/entorno").read_text().strip() != "SOCL-Lab-v1":
        raise SystemExit(2)
    sys.path.insert(0, "/opt/socl/zabbix")
    import configurar as c
    from vigilancia import WATCH, rules

    sys.path.insert(0, "/opt/socl")
    from zabbix.sender import HEADER, MAGIC, _read

    name = "SOCL-test-" + secrets.token_hex(10)
    values = dict.fromkeys(WATCH, 1)
    values.update(
        {
            "system.cpu.util[,idle]": 75,
            "vm.memory.size[available]": 2**31,
            "vfs.fs.size[/,pfree]": 55,
            "socl.demora": 5,
        }
    )

    def publicar():
        rows = [{"host": name, "key": key, "value": str(val)} for key, val in values.items()]
        body = json.dumps({"request": "sender data", "data": rows}).encode()
        with socket.create_connection(("127.0.0.1", 10051), timeout=3) as sock:
            deadline = time.monotonic() + 3
            sock.sendall(HEADER.pack(MAGIC, len(body), 0) + body)
            magic, size, reserved = HEADER.unpack(_read(sock, HEADER.size, deadline))
            if magic != MAGIC or not 0 < size < 65536 or reserved:
                raise RuntimeError("Respuesta de ensayo inválida.")
            receipt = json.loads(_read(sock, size, deadline))
        if receipt["response"] != "success" or not re.match(
            rf"processed:\s*{len(rows)};\s*failed:\s*0;", receipt.get("info", "")
        ):
            raise RuntimeError("El receptor no confirmó la serie de ensayo completa.")

    results = []
    with c.session() as api:
        group = api("hostgroup.create", name=name)["groupids"][0]
        host = None
        try:
            host = api(
                "host.create",
                host=name,
                groups=[{"groupid": group}],
                tags=[{"tag": "dominio", "value": "ensayo"}],
            )["hostids"][0]
            for key in WATCH:
                api(
                    "item.create",
                    hostid=host,
                    key_=key,
                    name=WATCH[key],
                    type=2,
                    value_type=0,
                    delay="0",
                    trapper_hosts="127.0.0.1",
                    history="1d",
                    trends="0",
                )
            for label, prio, expr in rules():
                api(
                    "trigger.create",
                    description="Ensayo · " + label,
                    expression=expr.replace("/SOCL-infra/", f"/{name}/"),
                    priority=prio,
                    tags=[{"tag": "dominio", "value": "ensayo"}],
                )
            c.run("zabbix_server", "-R", "config_cache_reload", capture_output=True)
            time.sleep(4)

            def check(expected):
                def match():
                    alarms = api(
                        "trigger.get", hostids=[host], output=["value", "description", "state"]
                    )
                    if any(a["state"] != "0" for a in alarms):
                        return False
                    active = [a["description"] for a in alarms if a["value"] == "1"]
                    return (
                        not active if not expected else len(active) == 1 and expected in active[0]
                    )

                c.wait_for(match, "resultado del caso sintético", 12)

            for label, repeats, changes, expected in [
                ("normal", 3, {}, None),
                ("transitorio", 1, {"proc.num[filebeat]": 0}, None),
                (
                    "transporte interrumpido",
                    3,
                    {"proc.num[filebeat]": 0, "socl.wazuh": 0},
                    "Filebeat",
                ),
                (
                    "dependencia del visor",
                    3,
                    {"net.tcp.listen[9200]": 0, "net.tcp.listen[18443]": 0, "socl.wazuh": 0},
                    "Indexer",
                ),
                (
                    "colector detenido",
                    3,
                    {"socl.monitor": 0, "socl.puente": 0, "socl.yamcs": 2, "socl.keycloak": 2},
                    "Colector local",
                ),
                (
                    "puente sin pulso",
                    3,
                    {"socl.puente": 0, "socl.yamcs": 2, "socl.keycloak": 2},
                    "Puente",
                ),
                ("diagnóstico vencido", 3, {"socl.wazuh": 2}, "falta el diagnóstico"),
                ("disco de Linux", 6, {"vfs.fs.size[/,pfree]": 8}, "libre en Linux"),
            ]:
                before = values.copy()
                values.update(changes)
                for _ in range(repeats):
                    publicar()
                    time.sleep(1.1)
                check(expected)
                values.update(before)
                publicar()
                time.sleep(1.1)
                check(None)
                results.append(label)
        finally:
            if host:
                api("host.delete", _ids=[host])
            api("hostgroup.delete", _ids=[group])
        if api("host.get", filter={"host": [name]}) or api(
            "hostgroup.get", filter={"name": [name]}
        ):
            raise RuntimeError("La limpieza del ensayo no pudo confirmarse.")
    print(json.dumps({"casos": results, "recuperacion": True, "retirado": True}))


if __name__ == "__main__":
    probar()
