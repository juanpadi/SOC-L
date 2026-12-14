"""Extensión de la copia descartable. Sólo se importa en el namespace de laboratorio."""

import base64
import hashlib
import http.client
import json
import os
import re
import secrets
import shutil
import subprocess
import time
from http.cookies import SimpleCookie
from pathlib import Path
from urllib.parse import urlencode

import aula_privada as a
import continuidad_privada as iso

ROOT = Path("/ingenieria")
CONFIG = a.END / "etc/estacion.conf"
SCREEN = a.END / "srv/estacion/presentacion.txt"
GOOD = b"formato=SOCL-1\nTCS_BAT_A=directa\nrevision=A\n"
DIFFERENT = b"formato=SOCL-1\nTCS_BAT_A=retenida\nrevision=B\n"
REVISION = b"formato=SOCL-1\nTCS_BAT_A=directa\nrevision=B\n"
CHANGED = "client_max_body_size 32;"
ORIGINAL = "client_max_body_size 2048;"
TOOLS = (
    "setpriv",
    "prlimit",
    "ps",
    "ip",
    "ss",
    "cat",
    "tail",
    "id",
    "ls",
    "stat",
    "cp",
    "ed",
    "diff",
    "curl",
    "nginx",
    "sha256sum",
    "grep",
    "find",
    "top",
)
COMMANDS = (
    "id",
    "ps -C nginx -o pid,user,stat,comm",
    "ip -brief address",
    "ip route",
    "ss -ltn",
    "ls -l /etc",
    "ls -l /var/log",
    "cat /etc/estacion.conf",
    "tail -n 12 /var/log/estacion.log",
    "stat /etc/estacion.conf",
    "diff -u /referencia/estacion.conf /etc/estacion.conf",
    "sha256sum /referencia/estacion.conf /etc/estacion.conf",
    "cp /referencia/estacion.conf /etc/estacion.conf",
    "ed -s /etc/estacion.conf",
    "nginx -t -c /etc/estacion.conf",
    "nginx -c /etc/estacion.conf",
    "curl -fsS --max-time 2 http://192.0.2.2:18120/ready",
    "cat /proc/self/status",
)


def userland():
    a.stage("raiz_de_ingenieria")
    iso.require(os.getpid() == 1 and not ROOT.exists())
    ROOT.mkdir()
    for p in ("usr/bin", "etc", "tmp", "referencia", "var/log/nginx", "proc", "dev"):
        (ROOT / p).mkdir(parents=True, exist_ok=True)
    (ROOT / "tmp").chmod(0o1777)
    shutil.chown(ROOT / "var/log/nginx", 65532, 65532)
    (ROOT / "etc/passwd").write_text(
        "ingenieria:x:65532:65532:Ingenieria:/tmp:/bin/false\nwww-data:x:33:33:nginx:/:/bin/false\n"
    )
    (ROOT / "etc/group").write_text("ingenieria:x:65532:\nwww-data:x:33:\n")
    (ROOT / "etc/nsswitch.conf").write_text("passwd: files\ngroup: files\nhosts: files\n")
    (ROOT / "etc/hosts").write_text("127.0.0.1 localhost\n")
    files = set()
    for name in TOOLS:
        original = shutil.which(name)
        iso.require(original and Path(original).resolve().is_relative_to("/usr"))
        shutil.copyfile(original, ROOT / "usr/bin" / name)
        (ROOT / "usr/bin" / name).chmod(0o555)
        deps = iso.run("ldd", original).decode()
        files.update(re.findall(r"(?:^|\s)(/[^ ]+) \(", deps))
    for filename in files:
        source = Path(filename)
        iso.require(source.resolve().is_relative_to("/usr"))
        target = ROOT / filename.lstrip("/")
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(source, target)
        target.chmod(0o555)
    iso.mount("/proc", ROOT / "proc")
    for device in ("null", "urandom", "zero"):
        (ROOT / "dev" / device).touch()
        iso.mount("/dev/" + device, ROOT / "dev" / device, readonly=False)
    (ROOT / "referencia/estacion.conf").write_text(a.NGINX)
    (ROOT / "referencia/estacion.conf").chmod(0o444)
    for source, destination, ro in (
        (CONFIG, "etc/estacion.conf", False),
        (a.END / "tmp/estacion.log", "var/log/estacion.log", True),
    ):
        name = ROOT / destination
        name.touch()
        iso.mount(source, name, readonly=ro)
    os.chown(CONFIG, 65532, 65532)
    CONFIG.chmod(0o644)
    (a.END / "tmp/estacion.log").chmod(0o644)
    for hidden in (
        "mnt",
        "sys",
        "var/ossec",
        "run",
        "etc/socl",
        "home",
        "dev/tty",
        "usr/bin/sh",
        "etc/shadow",
    ):
        iso.require(not (ROOT / hidden).exists())


def run(lab, words, stdin=b""):
    cmd = [
        *lab.inner,
        "chroot",
        str(ROOT),
        "/usr/bin/setpriv",
        "--bounding-set=-all",
        "--no-new-privs",
        "--reuid=65532",
        "--regid=65532",
        "--clear-groups",
        "/usr/bin/prlimit",
        "--core=0",
        "--cpu=3",
        "--as=134217728",
        "--nproc=32",
        "--nofile=64",
        "--fsize=65536",
        "--",
        "/usr/bin/" + words[0],
        *words[1:],
    ]
    p = subprocess.Popen(
        cmd,
        stdin=subprocess.PIPE,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        close_fds=True,
        env={"PATH": "/usr/bin:/usr/sbin", "LANG": "C", "HOME": "/tmp", "TERM": "dumb"},
    )
    try:
        out, err = p.communicate(stdin, timeout=6)
    except subprocess.TimeoutExpired:
        p.kill()
        p.communicate()
        raise
    output = (out + err)[:8192].decode("utf8", "replace")
    return {"code": p.returncode, "output": output, "pid": p.pid}


class Nativa:
    def __init__(self, lab):
        self.lab = lab
        self.valid = False
        self.backends = {}
        self.users = {}
        self.tags = {}
        self.screen_time = None
        self.started = int(time.time())
        self.latest = None
        userland()
        a.stage("privilegios_de_ingenieria")
        flags = run(lab, ["cat", "/proc/self/status"])["output"]
        for k in ("CapEff", "CapBnd", "CapPrm", "CapAmb"):
            iso.require(re.search("^" + k + r":\s+0+$", flags, re.M))
        iso.require(re.search(r"^NoNewPrivs:\s+1$", flags, re.M))
        iso.require("65532" in run(lab, ["id"])["output"])
        self.configure()
        self.dashboard = None
        if a.CYBER:
            a.stage("referencia_de_presentacion")
            SCREEN.write_bytes(GOOD)
            import linux_forense

            self.forensic = linux_forense.Console(self)

    def configure(self):
        a.stage("rol_de_consulta_aislado")
        with self.lab.config.session() as api:
            gid = api("hostgroup.get", filter={"name": ["SOCL-Aula"]})[0]["groupid"]
            self.group = api(
                "usergroup.create",
                name="Sólo la estación de práctica",
                hostgroup_rights=[{"id": gid, "permission": 2}],
                gui_access=1,
            )["usrgrpids"][0]
            reference = api("role.get", roleids=["1"], selectRules="extend")[0]["rules"]
            names = {
                "monitoring.dashboard",
                "monitoring.problems",
                "monitoring.latest_data",
                "monitoring.hosts",
            }
            self.role = api(
                "role.create",
                name="Consulta de estación",
                type=1,
                rules={
                    "ui.default_access": 0,
                    "actions.default_access": 0,
                    "api.access": 0,
                    "modules.default_access": 1,
                    "ui": [
                        {"name": item["name"], "status": int(item["name"] in names)}
                        for item in reference["ui"]
                    ],
                    "actions": [
                        {"name": item["name"], "status": 0} for item in reference["actions"]
                    ],
                },
            )["roleids"][0]
            role = api("role.get", roleids=[self.role], selectRules="extend")[0]["rules"]
            iso.require({row["name"] for row in role["ui"] if row["status"] == "1"} == names)
            iso.require(
                all(row["status"] == "0" for row in role["actions"]) and role["api.access"] == "0"
            )
            api(
                "dashboard.update",
                dashboardid=self.lab.panel,
                private=1,
                userGroups=[{"usrgrpid": self.group, "permission": 2}],
            )
        a.stage("inicio_frontend_zabbix")
        self.landing = "/zabbix.php?action=dashboard.view&dashboardid=" + str(int(self.lab.panel))
        test = self.open("zabbix", "s" + secrets.token_hex(8))
        page = self.web(test["id"], "GET", self.landing, "", b"")
        iso.require(
            page["status"] == 200 and b"Ground Segment Operations" in base64.b64decode(page["body"])
        )
        self.backends.pop(test["id"])

    def open(self, kind, alias):
        iso.require(re.fullmatch("s[a-f0-9]{16}", alias))
        if kind == "wazuh" and self.dashboard:
            return self.dashboard.open(alias)
        iso.require(kind == "zabbix" and len(self.users) < 64 and len(self.backends) < 64)
        if alias not in self.users:
            secret = secrets.token_urlsafe(30) + "-3Qb!"
            with self.lab.config.session() as api:
                api(
                    "user.create",
                    username=alias,
                    passwd=secret,
                    roleid=self.role,
                    usrgrps=[{"usrgrpid": self.group}],
                    url=self.landing.lstrip("/"),
                    lang="es_ES",
                    theme="dark-theme",
                    autologout="15m",
                )
            self.users[alias] = secret
        unique = secrets.token_hex(24)
        self.backends[unique] = {}
        login = urlencode(
            {"name": alias, "password": self.users[alias], "enter": "Sign in"}
        ).encode()
        reply = self.web(
            unique, "POST", "/index.php", "application/x-www-form-urlencoded", login, True
        )
        iso.require(reply["status"] in (302, 303) and self.backends[unique])
        return {"id": unique, "path": self.landing}

    def web(self, session, method, path, media, body, login=False):
        iso.require(
            method in ("GET", "POST") and path.startswith("/") and not path.startswith("//")
        )
        iso.require(len(path) < 8192 and not any(x in path for x in ("\n", "\r", "\\", "#", "..")))
        if session.startswith("w") and self.dashboard:
            iso.require(self.dashboard.ready())
            return self.dashboard.web(session, method, path, media, body)
        if not login:
            endpoint = path.split("?")[0]
            iso.require(
                endpoint
                in (
                    "/zabbix.php",
                    "/jsLoader.php",
                    "/chart.php",
                    "/chart2.php",
                    "/chart3.php",
                    "/chart4.php",
                    "/chart5.php",
                    "/chart6.php",
                    "/chart7.php",
                    "/history.php",
                    "/tr_events.php",
                    "/imgstore.php",
                    "/image.php",
                    "/browserwarning.php",
                    "/favicon.ico",
                    "/jsrpc.php",
                )
                or re.fullmatch(
                    r"/(?:assets|js|modules|widgets)/[\w./-]+\.(?:png|js|css|svg|ico|woff2?|gif)",
                    endpoint,
                )
            )
            from linux_zabbix import permit

            if not permit(method, path, media, body):
                raise PermissionError()
        cookies = self.backends[session]
        c = http.client.HTTPConnection("127.0.0.1", 18081, timeout=6)
        try:
            headers = {
                "Cookie": "; ".join(f"{k}={v}" for k, v in cookies.items()),
                "Content-Type": media,
                "X-Requested-With": "XMLHttpRequest",
            }
            if method == "GET" or login:
                headers.pop("X-Requested-With")
            c.request(method, path, body, headers)
            r = c.getresponse()
            content = r.read(6000001)
            iso.require(len(content) <= 6000000)
            for k, v in r.getheaders():
                if k.lower() == "set-cookie":
                    for name, m in SimpleCookie(v).items():
                        cookies[name] = m.value
            return {
                "status": r.status,
                "body": base64.b64encode(content).decode("ascii"),
                "type": r.getheader("Content-Type") or "application/octet-stream",
                "location": r.getheader("Location") or "",
            }
        finally:
            c.close()

    def outage(self):
        iso.require(self.lab.nginx.poll() is None)
        self.lab.command("detener", {})
        self.valid = False
        CONFIG.write_text(a.NGINX.replace(ORIGINAL, CHANGED))
        return self.lab.inspect()

    def native(self, text, newline=None):
        iso.require(text in COMMANDS)
        words = text.split()
        if text == "nginx -c /etc/estacion.conf":
            iso.require(
                self.valid and CONFIG.read_text() == a.NGINX and self.lab.nginx.poll() is not None
            )
            self.lab.nginx = iso.start(
                *self.lab.inner,
                "chroot",
                "--userspec=www-data:www-data",
                str(a.END),
                "/usr/sbin/nginx",
                "-c",
                "/etc/estacion.conf",
                "-g",
                "daemon off; master_process off;",
            )
            iso.wait(a.ready, self.lab.nginx, 10)
            self.valid = False
            self.lab.notice("RECUPERAR")
            return {"code": 0, "output": "", "pid": self.lab.nginx.pid}
        stdin = b""
        if words[0] == "ed":
            iso.require(type(newline) is list and len(newline) == 2)
            line, new = newline
            allowed = a.NGINX.splitlines()
            iso.require(type(line) is int and 1 <= line <= len(allowed))
            expected = allowed[line - 1]
            iso.require(expected.strip() == ORIGINAL and new.strip() == ORIGINAL)
            stdin = f"{line}c\n{expected}\n.\nw\nq\n".encode()
        if words[0] in ("cp", "ed"):
            iso.require(self.lab.nginx.poll() is not None)
            self.valid = False
        if words[0] == "nginx":
            iso.require(CONFIG.read_text() in (a.NGINX, a.NGINX.replace(ORIGINAL, CHANGED)))
        result = run(self.lab, words, stdin)
        if words[0] == "nginx":
            self.valid = result["code"] == 0 and CONFIG.read_text() == a.NGINX
        return result

    def screen(self, action):
        iso.require(a.CYBER)
        if action != "estado":
            self.forensic.change(action)
        current = self.forensic.read()
        digest = hashlib.sha256(current).hexdigest()
        report = dict(
            integra=current == GOOD,
            sha256=digest,
            referencia=hashlib.sha256(GOOD).hexdigest(),
            fuente=self.forensic.source(),
            regla=None,
            hora=None,
            evento=None,
        )
        log = Path("/var/ossec/logs/alerts/alerts.json")
        if log.exists() and self.screen_time:
            with log.open("rb") as f:
                f.seek(max(0, log.stat().st_size - 524288))
                for row in reversed(f.readlines()):
                    if not row.startswith(b"{") or not row.endswith(b"\n"):
                        continue
                    event = json.loads(row)
                    check = event.get("syscheck", {})
                    if (
                        event["rule"]["id"] == "550"
                        and event.get("agent", {}).get("name") == "terminal-aula"
                        and check.get("path") == "/srv/estacion/presentacion.txt"
                        and check.get("sha256_after") == digest
                    ):
                        when = float(event["id"].split(".")[0])
                        if when < int(self.screen_time) or (
                            event["id"] in self.tags and event["id"] != self.latest
                        ):
                            continue
                        report.update(regla="550", hora=event["timestamp"], evento=event["id"])
                        if event["id"] not in self.tags:
                            self.tags[event["id"]] = True
                            self.latest = event["id"]
                            self.forensic.observe(report)
                            self.lab.events.append(
                                dict(
                                    rule="550",
                                    action="CAMBIO DE PRESENTACIÓN",
                                    domain="integridad",
                                    level=event["rule"]["level"],
                                    timestamp=event["timestamp"],
                                    event_id=event["id"],
                                    agent="terminal-aula",
                                    path=check["path"],
                                )
                            )
                        break
        return report

    def command(self, action, data):
        if action == "pro-profile":
            import linux_proxy

            return linux_proxy.profile(self.lab)
        if action == "pro-wazuh":
            iso.require(a.CYBER)
            if not self.dashboard:
                ns = {"__name__": "wazuh_aislado"}
                exec(globals()["SOURCE"], ns)
                self.dashboard = ns["Panel"](self.started)
            return self.dashboard.status()
        if action == "pro-open":
            return self.open(data["kind"], data["alias"])
        if action == "pro-web":
            return self.web(
                data["sid"],
                data["method"],
                data["path"],
                data["media"],
                base64.b64decode(data["body"], validate=True),
            )
        if action == "pro-close":
            self.backends.pop(data["sid"], None)
            if self.dashboard:
                self.dashboard.sessions.pop(data["sid"], None)
            return {"ok": True}
        if action == "pro-salud":
            return {
                "zabbix": iso.port(18081),
                "wazuh": bool(self.dashboard and self.dashboard.ready()),
            }
        if action == "pro-command":
            return self.native(data["command"], data.get("edit"))
        if action == "pro-list":
            return {"commands": COMMANDS}
        if action == "pro-stop":
            return self.outage()
        if action == "pro-screen":
            return self.screen(data["mode"])
        if action == "pro-source":
            iso.require(a.CYBER)
            return {"fuente": self.forensic.source()}
        if action == "pro-forensics":
            iso.require(a.CYBER)
            return self.forensic.execute(data)
        raise ValueError("Operación no admitida")
