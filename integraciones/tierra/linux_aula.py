"""Se ejecuta en la raíz y las redes desechables. Nunca en la instancia SOCL en servicio."""

import hashlib
import http.client
import json
import os
import re
import shutil
import socket
import sys
import time
import xml.etree.ElementTree as ET
from pathlib import Path

import continuidad_privada as iso

END = Path("/terminal")
AG = END / "var/ossec"
MGR = Path("/var/ossec")
IP = "192.0.2.2"
IF = "aula-ep"
PORT = 18120
ITEM = f"net.tcp.service[http,{IP},{PORT}]"
LATENCY = f"net.tcp.service.perf[http,{IP},{PORT}]"
ARTIFACT = END / "srv/estacion/novedad-aula.txt"
CUSTODY = END / "srv/custodia/novedad-aula.txt"
NOTICE = b"SOCL - ejercicio de integridad. Archivo de texto sin instrucciones.\n"
NGINX = """
pid /tmp/estacion.pid;
error_log /tmp/estacion.log notice;
events { worker_connections 64; }
http {
    access_log /tmp/solicitudes.log;
    client_body_temp_path /tmp/client;
    proxy_temp_path /tmp/proxy;
    fastcgi_temp_path /tmp/fastcgi;
    uwsgi_temp_path /tmp/uwsgi;
    scgi_temp_path /tmp/scgi;
    server {
        listen 192.0.2.2:18120;
        location / { default_type text/plain; return 200 "SOCL-AULA"; }
    }
}
"""
AGENT_XML = """<ossec_config>
<client><server><address>192.0.2.1</address><port>1514</port><protocol>tcp</protocol></server>
<notify_time>10</notify_time><time-reconnect>12</time-reconnect>
<enrollment><enabled>no</enabled></enrollment></client>
<rootcheck><disabled>yes</disabled></rootcheck>
<sca><enabled>no</enabled></sca>
<wodle name="syscollector"><disabled>yes</disabled></wodle>
<active-response><disabled>yes</disabled></active-response>
<syscheck><disabled>no</disabled><frequency>60</frequency><scan_on_start>yes</scan_on_start>
<directories realtime="yes" check_all="yes">/srv/estacion</directories>
</syscheck>
</ossec_config>
"""


def stage(name):
    iso.stage = name


def emit(**doc):
    print(json.dumps(doc, ensure_ascii=True), flush=True)


def ready():
    c = http.client.HTTPConnection(IP, PORT, timeout=1)
    try:
        c.request("GET", "/ready")
        r = c.getresponse()
        return r.status == 200 and r.read(32) == b"SOCL-AULA"
    except (OSError, http.client.HTTPException):
        return False
    finally:
        c.close()


def files():
    stage("terminal")
    END.mkdir()
    if globals().get("CYBER", True):
        iso.run("dpkg-deb", "-x", "/agente.deb", END)
    for item in (
        "usr",
        "dev",
        "proc",
        "tmp",
        "srv/estacion",
        "srv/custodia",
        "var/log/nginx",
        "etc",
    ):
        (END / item).mkdir(parents=True, exist_ok=True)
    for d in ("usr", "proc"):
        iso.mount("/" + d, END / d)
    for d in ("null", "zero", "random", "urandom", "full", "tty"):
        (END / "dev" / d).touch()
        iso.mount("/dev/" + d, END / "dev" / d, readonly=False)
    for d in ("bin", "lib", "lib64", "sbin"):
        (END / d).symlink_to("usr/" + d)
    for f in (
        "passwd",
        "group",
        "nsswitch.conf",
        "ld.so.cache",
        "localtime",
        "hosts",
        "services",
        "protocols",
    ):
        shutil.copyfile(Path("/etc") / f, END / "etc" / f)
    (END / "tmp").chmod(0o1777)
    (END / "srv/custodia").chmod(0o700)
    shutil.chown(END / "var/log/nginx", "www-data", "www-data")
    (END / "etc/estacion.conf").write_text(NGINX)
    if not globals().get("CYBER", True):
        return
    (AG / "etc/ossec.conf").write_text(AGENT_XML)
    for p in ("queue", "logs", "var", "tmp", "etc/shared"):
        base = AG / p
        base.mkdir(parents=True, exist_ok=True)
        for file in [base, *base.rglob("*")]:
            if not file.is_symlink():
                shutil.chown(file, "wazuh", "wazuh")
    for f in ["ossec.conf", "client.keys"]:
        shutil.chown(AG / "etc" / f, "root", "wazuh")
        (AG / "etc" / f).chmod(0o640)


def setup_manager():
    stage("configuracion_wazuh")
    cfg = MGR / "etc/ossec.conf"
    xml = ET.parse(cfg)
    xml.find("remote/local_ip").text = "192.0.2.1"
    xml.find("indexer/enabled").text = "no"
    iso.require(xml.findtext("active-response/disabled") == "yes")
    ET.SubElement(xml.find("ruleset"), "rule_include").text = "ruleset/rules/0015-ossec_rules.xml"
    # Sólo en la copia, sin leer eventos anteriores de operación.
    xml.find("localfile/location").text = "/var/lib/socl/entrada/aula.jsonl"
    path = Path("/var/lib/socl/entrada/aula.jsonl")
    path.touch(exist_ok=False)
    path.chmod(0o640)
    shutil.chown(path, "socl-export", "socl-read")
    xml.write(cfg)
    rules = MGR / "etc/rules/reglas_identidad.xml"
    data = rules.read_text()
    iso.require(data.count("^socl$") == 1)
    rules.write_text(data.replace("^socl$", "^aula$"))
    if globals().get("RECEPCION"):
        with rules.open("a") as f:
            f.write(globals()["RULES7"])
    stage("alta_de_terminal")
    iso.run("/var/ossec/bin/manage_agents", "-a", IP, "-n", "terminal-aula")
    key = next(
        x for x in (MGR / "etc/client.keys").read_text().splitlines() if " terminal-aula " in x
    )
    (AG / "etc/client.keys").write_text(key + "\n")
    stage("arranque_wazuh")
    iso.run("/var/ossec/bin/wazuh-control", "start")


class Aula:
    def __init__(self):
        stage("aislamiento")
        iso.require(os.getpid() == 1 and os.geteuid() == 0 and socket.if_nameindex() == [(1, "lo")])
        iso.require(
            not Path("/run/systemd/private").exists()
            and not any(p.is_mount() for p in Path("/mnt").glob("[a-z]"))
        )
        iso.require(not iso.run("ip", "route", "show", "default"))
        files()
        stage("red_privada")
        self.session = iso.start("unshare", "--net", "sleep", "infinity")
        iso.wait(
            lambda: (
                os.readlink(f"/proc/{self.session.pid}/ns/net") != os.readlink("/proc/self/ns/net")
            ),
            self.session,
            10,
        )
        self.inner = ["nsenter", "-t", str(self.session.pid), "-n", "--"]
        self.sandbox = [*self.inner, "chroot", str(END)]
        iso.run("ip", "link", "add", "aula-gs", "type", "veth", "peer", "name", IF)
        iso.run("ip", "link", "set", IF, "netns", str(self.session.pid))
        iso.run("ip", "addr", "add", "192.0.2.1/30", "dev", "aula-gs")
        iso.run("ip", "link", "set", "aula-gs", "up")
        iso.run(*self.inner, "ip", "link", "set", "lo", "up")
        iso.run(*self.inner, "ip", "addr", "add", IP + "/30", "dev", IF)
        self.link("up")
        iso.require(not iso.run(*self.inner, "ip", "route", "show", "default"))
        stage("servicio_estacion")
        self.nginx = None
        self.event = None
        self.start_service()
        startup = sys.modules.get("linux_proxy") if globals().get("PROFESIONAL") else None
        if hasattr(startup, "preparar"):
            startup.preparar(self)
        else:
            if globals().get("CYBER", True):
                setup_manager()
            stage("agente_terminal")
            self.clients = []
            for daemon in (
                ("wazuh-agentd", "wazuh-syscheckd") if globals().get("CYBER", True) else ()
            ):
                self.clients.append(iso.start(*self.sandbox, "/var/ossec/bin/" + daemon, "-f"))
            stage("servicios_zabbix")
            iso.zabbix()
            self.configure_probe()
        stage("agente_conectado")
        self.wait_agent()
        # El montaje proc privado enumera sólo los procesos del aula.
        memory = []
        for path in Path("/proc").glob("[0-9]*/smaps_rollup"):
            try:
                memory.extend(
                    int(line.split()[1])
                    for line in path.read_text().splitlines()
                    if line.startswith("Pss:")
                )
            except OSError:
                continue
        self.info = dict(
            ready=True,
            interfaces=2,
            default_routes=0,
            agent=globals().get("CYBER", True),
            zabbix=True,
            service=ready(),
            linux_pss_kib=sum(memory),
            processes_sampled=len(memory),
        )
        if not globals().get("RECEPCION"):
            emit(**self.info)

    def provisionar(self):
        import configurar as c

        self.config = c
        stage("sonda_zabbix")
        with c.session() as api:
            name = "SOCL-Aula"
            gid = api("hostgroup.create", name=name)["groupids"][0]
            # El grupo de consulta del laboratorio ya tiene permiso de lectura.
            visible = api("hostgroup.get", filter={"name": ["SOCL / Laboratorio"]})[0]["groupid"]
            self.hid = api(
                "host.create",
                host=name,
                groups=[{"groupid": gid}, {"groupid": visible}],
                interfaces=[
                    {"type": 1, "main": 1, "useip": 1, "ip": IP, "dns": "", "port": "10050"}
                ],
            )["hostids"][0]
            self.iid = api(
                "item.create",
                hostid=self.hid,
                key_=ITEM,
                name="Servicio de estación de aula",
                type=3,
                value_type=3,
                delay="2s",
                history="1d",
                trends="0",
            )["itemids"][0]
            self.latency = api(
                "item.create",
                hostid=self.hid,
                key_=LATENCY,
                name="Tiempo de respuesta HTTP de la estación de aula",
                type=3,
                value_type=0,
                units="s",
                delay="2s",
                history="1d",
                trends="0",
            )["itemids"][0]
            silence = api(
                "trigger.create",
                description="Aula · sin datos de la sonda",
                expression=f"nodata(/{name}/{ITEM},60s)=1",
                priority=3,
            )["triggerids"][0]
            self.tid = api(
                "trigger.create",
                description="Aula · estación sin HTTP",
                expression=f"count(/{name}/{ITEM},#3)=3 and max(/{name}/{ITEM},#3)=0",
                priority=3,
                dependencies=[{"triggerid": silence}],
            )["triggerids"][0]
        if globals().get("PROFESIONAL"):
            self.configure_metrics()

    def configure_probe(self):
        if not getattr(self, "startup", None):
            self.provisionar()
            if globals().get("PROFESIONAL"):
                # Recarga explícita sólo en el servidor de la copia de este PID 1.
                iso.run(
                    "zabbix_server",
                    "-c",
                    "/etc/zabbix/zabbix_server.conf",
                    "-R",
                    "config_cache_reload",
                    **iso.permissions("zabbix"),
                )
        stage("comprobar_zabbix")
        self.confirm_probe()

    def confirm_probe(self):
        self.observe(1, 0)

    def link(self, value):
        iso.require(value in {"up", "down"} and self.session.poll() is None)
        iso.run(*self.inner, "ip", "link", "set", IF, value)

    def start_service(self):
        iso.require(self.nginx is None or self.nginx.poll() is not None)
        cmd = [
            *self.inner,
            "chroot",
            "--userspec=www-data:www-data",
            str(END),
            "/usr/sbin/nginx",
            "-c",
            "/etc/estacion.conf",
        ]
        iso.run(*cmd, "-t")
        self.nginx = iso.start(*cmd, "-g", "daemon off; master_process off;")
        iso.wait(ready, self.nginx, 10)

    def wait_agent(self):
        if not globals().get("CYBER", True):
            return

        def connected():
            iso.require(all(p.poll() is None for p in self.clients))
            info = iso.run("/var/ossec/bin/agent_control", "-lc")
            log = AG / "logs/ossec.log"
            return (
                b"terminal-aula" in info
                and log.exists()
                and "File integrity monitoring scan ended" in log.read_text(errors="ignore")
            )

        iso.wait(connected, seconds=45)

    def observe(self, value, problem):
        barrier = int(time.time())
        with self.config.session(viewer=True) as api:

            def read():
                record = api(
                    "item.get", itemids=[self.iid], output=["state", "lastvalue", "lastclock"]
                )[0]
                rule = api(
                    "trigger.get", triggerids=[self.tid], output=["value", "state", "lastchange"]
                )[0]
                if (
                    record["state"] == rule["state"] == "0"
                    and record["lastvalue"] == str(value)
                    and rule["value"] == str(problem)
                    and int(record["lastclock"]) > barrier
                    and -2 <= time.time() - int(record["lastclock"]) <= 10
                ):
                    return {
                        "value": value,
                        "problem": bool(problem),
                        "at": int(record["lastclock"]),
                    }
                return None

            return iso.wait(read, seconds=35)

    def inspect(self):
        interface = json.loads(iso.run(*self.inner, "ip", "-j", "addr", "show", "dev", IF))[0]
        log = END / "tmp/estacion.log"
        listening = iso.run(*self.inner, "ss", "-ltnH", "sport", "=", str(PORT))
        up = self.nginx.poll() is None
        process = iso.run("ps", "-eo", "pid=,comm=").decode().splitlines()
        return {
            "link": "UP" in interface["flags"],
            "interface": IF,
            "ipv4": [
                f"{item['local']}/{item['prefixlen']}"
                for item in interface["addr_info"]
                if item["family"] == "inet"
            ],
            "port": PORT,
            "pid": self.nginx.pid if up else None,
            "listening": bool(listening.strip()),
            "process": up and any(row.split() == [str(self.nginx.pid), "nginx"] for row in process),
            "http": ready(),
            "log_lines": len(log.read_bytes().splitlines()) if log.exists() else 0,
        }

    def command(self, action, data):
        if action == "identidad":
            row = data["event"]
            iso.require(
                set(row)
                == {
                    "socl_stream",
                    "idp_realm",
                    "idp_action",
                    "observed_at",
                    "actor_ref",
                    "event_id",
                }
            )
            iso.require(
                row["socl_stream"] == "socl.keycloak.v1"
                and row["idp_realm"] == "aula"
                and row["idp_action"] == "UPDATE_TOTP"
            )
            iso.require(
                all(re.fullmatch("[a-f0-9]{32}", row[k]) for k in ("actor_ref", "event_id"))
            )
            iso.require(re.fullmatch(r"\d{4}-\d\d-\d\dT\d\d:\d\d:\d\d\.\d{3}Z", row["observed_at"]))
            with Path("/var/lib/socl/entrada/aula.jsonl").open("ab") as out:
                out.write((json.dumps(row) + "\n").encode())
            self.event = row["event_id"]
            if globals().get("RECEPCION"):
                return {"queued": True}
            return iso.wait(lambda: alert("110725", self.event), seconds=30)
        if action == "wazuh":
            records = [alert(rule) for rule in ("554", "553")]
            if self.event:
                records.append(alert("110725", self.event))
            return {"alerts": [row for row in records if row]}
        if action == "zabbix":
            with self.config.session(viewer=True) as api:
                r = api("item.get", itemids=[self.iid], output=["state", "lastvalue", "lastclock"])[
                    0
                ]
                latency = api(
                    "item.get", itemids=[self.latency], output=["state", "lastvalue", "lastclock"]
                )[0]
                duration = float(latency["lastvalue"] or 0)
                t = api(
                    "trigger.get", triggerids=[self.tid], output=["state", "value", "lastchange"]
                )[0]
                return {
                    "key": ITEM,
                    "value": int(r["lastvalue"]),
                    "measured": int(r["lastclock"]),
                    "duration_ms": round(duration * 1000, 3)
                    if latency["state"] == "0"
                    and duration > 0
                    and -2 <= time.time() - int(latency["lastclock"]) <= 10
                    else None,
                    "age_s": int(time.time()) - int(r["lastclock"]),
                    "valid": r["state"] == t["state"] == "0",
                    "problem": t["value"] == "1",
                    "changed": int(t["lastchange"]),
                }
        if action == "registros":
            log = (END / "tmp/estacion.log").read_text(errors="replace").splitlines()
            return {
                "nginx": [line[:180] for line in log[-10:] if "notice" in line],
                "interface": json.loads(
                    iso.run(*self.inner, "ip", "-j", "link", "show", "dev", IF)
                )[0]["operstate"],
                "running": self.nginx.poll() is None,
            }
        if action == "estado":
            return self.inspect()
        if action == "detener":
            iso.require(self.nginx.poll() is None)
            self.nginx.terminate()
            self.nginx.wait(timeout=8)
            return self.inspect()
        if action == "recuperar":
            (END / "etc/estacion.conf").write_text(NGINX)
            self.start_service()
            return self.inspect()
        if action == "sonda":
            iso.require(data.get("up") in (0, 1))
            return self.observe(int(data["up"]), int(not data["up"]))
        if action in ("aislar", "reconectar"):
            self.link("down" if action == "aislar" else "up")
            if action == "reconectar":
                iso.wait(ready, seconds=12)
                self.wait_agent()
            return {**self.inspect(), "changed": int(time.time())}
        if action == "artefacto":
            with ARTIFACT.open("xb") as fp:
                fp.write(NOTICE)
            return {"sha256": hashlib.sha256(NOTICE).hexdigest()}
        if action == "cuarentena":
            iso.require(not self.inspect()["link"] and not CUSTODY.exists())
            iso.require(
                ARTIFACT.is_file() and not ARTIFACT.is_symlink() and ARTIFACT.read_bytes() == NOTICE
            )
            ARTIFACT.rename(CUSTODY)
            CUSTODY.chmod(0o400)
            payload = CUSTODY.read_bytes()
            return {
                "absent": not ARTIFACT.exists(),
                "intact": payload == NOTICE,
                "sha256": hashlib.sha256(payload).hexdigest(),
            }
        if action == "fim":
            target = data["rule"]
            iso.require(target in ("554", "553"))
            found = iso.wait(lambda: alert(target), seconds=45)
            return found
        raise ValueError("comando")


def alert(rule, event=None):
    file = Path("/var/ossec/logs/alerts/alerts.json")
    if not file.exists():
        return None
    with file.open("rb") as stream:
        stream.seek(max(0, file.stat().st_size - 524288))
        for row in reversed(stream.readlines()):
            if not row.startswith(b"{") or not row.endswith(b"\n"):
                continue
            doc = json.loads(row)
            if doc.get("rule", {}).get("id") != rule:
                continue
            if event:
                if doc.get("data", {}).get("event_id") != event:
                    continue
            elif (
                doc.get("agent", {}).get("name") != "terminal-aula"
                or doc.get("syscheck", {}).get("path") != "/srv/estacion/novedad-aula.txt"
            ):
                continue
            context = (
                {"realm": "aula", "user": "prueba-estacion", "action": "UPDATE_TOTP"}
                if event
                else {"agent": "terminal-aula", "path": "/srv/estacion/novedad-aula.txt"}
            )
            if rule == "110752":
                context = {"operacion": doc.get("data", {}).get("operacion")}
            return {
                "rule": rule,
                "timestamp": doc["timestamp"],
                "level": doc["rule"]["level"],
                **context,
            }
    return None


def main():
    lab = Aula()
    while True:
        b = sys.stdin.buffer.readline(4097)
        if not b or len(b) > 4096:
            break
        request = json.loads(b)
        if request["action"] == "fin":
            break
        try:
            result = lab.command(request["action"], request)
        except Exception as e:
            result = {"error": type(e).__name__}
        emit(**result)
    os._exit(0)


if __name__ == "__main__" and not globals().get("RECEPCION"):
    main()
