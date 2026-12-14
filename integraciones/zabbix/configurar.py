"""Aprovisionamiento de SOCL-Lab. Las credenciales permanecen en el sistema Linux."""

import gzip
import json
import os
import secrets
import shutil
import socket
import subprocess
import sys
import time
import urllib.request
from contextlib import contextmanager
from pathlib import Path

import bcrypt
from plantilla import FIELDS, META
from vigilancia import WATCH, agent_lines, sync_rules

HOME = Path("/opt/socl/zabbix")
SECRETS = Path("/etc/socl/zabbix")
URL = "http://127.0.0.1:18081/"
WEB = "http://127.0.0.3:18081/"
HOST = "SOCL-etapa4"
INFRA = "SOCL-infra"
UNITS = [
    "postgresql@16-main",
    "zabbix-server",
    "zabbix-agent",
    "php8.3-fpm",
    "nginx",
    "socl-zabbix",
]


def run(*args, **kwargs):
    return subprocess.run(args, check=True, **kwargs)


def service(action, *units):
    run("systemctl", action, *units)


def save(path, text, group="root", mode=0o640):
    target = Path(path)
    with target.open("w", encoding="utf-8") as file:
        os.fchmod(file.fileno(), mode)
        shutil.chown(target, "root", group)
        file.write(text)


def keys():
    return json.loads((SECRETS / "cuentas.json").read_text())


def sql(query, db="zabbix"):
    p = subprocess.run(
        ["runuser", "-u", "postgres", "--", "psql", "-XqAt", "-v", "ON_ERROR_STOP=1", "-d", db],
        input=query.encode() if isinstance(query, str) else query,
        capture_output=True,
    )
    if p.returncode:
        raise RuntimeError("Falló PostgreSQL. Revisá su registro dentro del laboratorio.")
    return p.stdout.decode().strip()


def database():
    SECRETS.mkdir(mode=0o700, exist_ok=True)
    os.chmod(SECRETS, 0o700)
    config = "/etc/postgresql/16/main/"
    save(config + "start.conf", "manual\n", "postgres")
    save(
        config + "conf.d/socl.conf",
        """listen_addresses = ''
shared_buffers = 96MB
max_connections = 80
password_encryption = 'scram-sha-256'
""",
        "postgres",
    )
    save(
        config + "pg_hba.conf",
        """local all postgres peer
local zabbix zabbix scram-sha-256
""",
        "postgres",
    )
    service("daemon-reload")
    service("start", UNITS[0])
    if not (SECRETS / "cuentas.json").exists():
        if sql("SELECT 1 FROM pg_database WHERE datname='zabbix'", "postgres"):
            raise RuntimeError(
                "Base existente sin credenciales. Recuperá la copia del laboratorio."
            )
        save(
            SECRETS / "cuentas.json",
            json.dumps(
                {role: secrets.token_urlsafe(26) + "-1aB!" for role in ("db", "admin", "visor")}
            ),
            mode=0o600,
        )
    dbpass = keys()["db"]
    if not sql("SELECT 1 FROM pg_roles WHERE rolname='zabbix'", "postgres"):
        sql(f"CREATE ROLE zabbix LOGIN PASSWORD '{dbpass}'", "postgres")
    if not sql("SELECT 1 FROM pg_database WHERE datname='zabbix'", "postgres"):
        sql("CREATE DATABASE zabbix OWNER zabbix ENCODING 'UTF8' TEMPLATE template0", "postgres")
    if not sql("SELECT to_regclass('public.users')"):
        with gzip.open("/usr/share/zabbix-sql-scripts/postgresql/server.sql.gz") as archive:
            sql(b"BEGIN; SET ROLE zabbix;\n" + archive.read() + b"\nCOMMIT;\n")
    if sql("SELECT username FROM users WHERE userid=1") == "Admin":
        hashed = bcrypt.hashpw(keys()["admin"].encode(), bcrypt.gensalt(prefix=b"2b"))
        pw = hashed.decode().replace("$2b$", "$2y$")
        sql(
            f"UPDATE users SET username='admin-socl',passwd='{pw}',lang='es_ES',theme='blue-theme' WHERE userid=1;"
        )
    if sql("SELECT username FROM users WHERE userid=1") != "admin-socl":
        raise RuntimeError("Identidad de administración inesperada.")
    sql("UPDATE hosts SET status=1 WHERE host='Zabbix server' AND status=0;")
    sql("UPDATE usrgrp SET users_status=1 WHERE name='Guests';")


def configure():
    database()
    for locale in ("es_ES", "en_US"):
        if locale + ".utf8" not in run("locale", "-a", capture_output=True).stdout.decode():
            run("localedef", "-i", locale, "-f", "UTF-8", locale + ".UTF-8")
    if not shutil.which("zabbix_server"):
        raise RuntimeError("Se requieren los paquetes del servidor.")
    if subprocess.run(["id", "-u", "socl-zbx"], capture_output=True).returncode:
        run("useradd", "--system", "--user-group", "-M", "-s", "/usr/sbin/nologin", "socl-zbx")
    dbpass = keys()["db"]
    save(
        "/etc/zabbix/zabbix_server.conf",
        f"""LogFile=/var/log/zabbix/zabbix_server.log
LogFileSize=4
PidFile=/run/zabbix/zabbix_server.pid
SocketDir=/run/zabbix
ListenIP=127.0.0.1
ListenPort=10051
DBHost=/var/run/postgresql
DBName=zabbix
DBUser=zabbix
DBPassword={dbpass}
CacheSize=32M
HistoryCacheSize=8M
TrendCacheSize=4M
ValueCacheSize=8M
StartPollers=1
StartTrappers=2
StartDiscoverers=0
StartPingers=0
StartHTTPPollers=0
StartTimers=1
StartAlerters=1
StartPreprocessors=2
CacheUpdateFrequency=10
Timeout=3
""",
        "zabbix",
    )
    save(
        "/etc/zabbix/zabbix_agentd.conf",
        f"""PidFile=/run/zabbix/zabbix_agentd.pid
LogFile=/var/log/zabbix/zabbix_agentd.log
LogFileSize=4
Server=127.0.0.1
ListenIP=127.0.0.1
ListenPort=10050
StartAgents=2
Hostname=SOCL-infra
{agent_lines()}
""",
        "zabbix",
    )
    shutil.chown("/etc/zabbix/web", "root", "www-data")
    os.chmod("/etc/zabbix/web", 0o750)
    save(
        "/etc/zabbix/web/zabbix.conf.php",
        f"""<?php
$DB['TYPE'] = 'POSTGRESQL';
$DB['SERVER'] = '/var/run/postgresql';
$DB['PORT'] = '0';
$DB['DATABASE'] = 'zabbix';
$DB['USER'] = 'zabbix';
$DB['PASSWORD'] = '{dbpass}';
$DB['SCHEMA'] = '';
$DB['ENCRYPTION'] = false;
$ZBX_SERVER = '127.0.0.1';
$ZBX_SERVER_PORT = '10051';
$ZBX_SERVER_NAME = 'SOCL · Infraestructura';
$IMAGE_FORMAT_DEFAULT = IMAGE_FORMAT_PNG;
if (is_readable('/etc/zabbix/saml/sso.php')) {{ require '/etc/zabbix/saml/sso.php'; }}
""",
        "www-data",
    )
    save(
        "/etc/php/8.3/fpm/conf.d/99-socl.ini",
        """date.timezone=UTC
post_max_size=16M
max_execution_time=300
max_input_time=300
memory_limit=128M
session.cookie_httponly=1
session.cookie_samesite=Lax
display_errors=Off
""",
        mode=0o644,
    )
    site = Path("/etc/nginx/sites-enabled/default")
    if site.is_symlink() and site.resolve() == Path("/etc/nginx/sites-available/default"):
        site.unlink()
    save(
        "/etc/nginx/sites-enabled/socl.conf",
        r"""server {
    listen 127.0.0.1:18081;
    server_name 127.0.0.1 127.0.0.3 localhost;
    if ($host !~ ^(127\.0\.0\.[13]|localhost)$) { return 403; }
    root /usr/share/zabbix;
    index index.php;
    server_tokens off;
    client_max_body_size 16m;
    access_log off;
    location ~ ^/(conf|include|locale|vendor|app|local|tests|modules|\.)(/|$) { deny all; }
    location ~ ^/(setup|api_scim)\.php$ { deny all; }
    location = /api_jsonrpc.php {
        if ($host != 127.0.0.1) { return 403; }
        include fastcgi.conf;
        fastcgi_pass unix:/run/php/php8.3-fpm.sock;
    }
    location ~ ^/[^/]+\.php$ {
        try_files $uri =404;
        include fastcgi.conf;
        fastcgi_pass unix:/run/php/php8.3-fpm.sock;
        fastcgi_read_timeout 300;
    }
    location ~ \.php { deny all; }
    location / { try_files $uri $uri/ =404; }
}
""",
        mode=0o644,
    )
    save(
        "/etc/systemd/system/socl-zabbix.service",
        """[Unit]
Description=Observación local SOCL hacia Zabbix
After=zabbix-server.service
[Service]
User=socl-zbx
Group=socl-zbx
SupplementaryGroups=socl-read
WorkingDirectory=/opt/socl
StateDirectory=socl-zabbix
StateDirectoryMode=0755
Environment=PYTHONNOUSERSITE=1
ExecStart=/usr/bin/python3 -B -m zabbix.monitor
Restart=on-failure
RestartSec=5
NoNewPrivileges=true
ProtectSystem=strict
ProtectHome=true
PrivateTmp=true
PrivateDevices=true
InaccessiblePaths=/etc/socl/zabbix /etc/zabbix /var/lib/postgresql
RestrictAddressFamilies=AF_UNIX AF_INET
""",
        mode=0o644,
    )
    run("nginx", "-t")
    run("zabbix_server", "-T", "-c", "/etc/zabbix/zabbix_server.conf")
    service("daemon-reload")
    service("restart", *UNITS[1:])


@contextmanager
def session(viewer=False):
    opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))
    headers = {"Content-Type": "application/json"}

    def api(method, **params):
        if "_ids" in params:
            params = params["_ids"]
        body = json.dumps({"jsonrpc": "2.0", "method": method, "params": params, "id": 1})
        req = urllib.request.Request(URL + "api_jsonrpc.php", body.encode(), headers)
        with opener.open(req, timeout=15) as response:
            data = json.load(response)
        if "error" in data:
            detail = (
                data["error"]["data"]
                if method not in ("user.login", "user.create")
                else "revisá la cuenta local"
            )
            raise RuntimeError(f"{method}: {detail}")
        return data["result"]

    role = "visor" if viewer else "admin"
    token = api("user.login", username=role + "-socl", password=keys()[role])
    headers["Authorization"] = "Bearer " + token
    try:
        yield api
    finally:
        api("user.logout")


def import_template(api):
    rule = {"createMissing": True, "updateExisting": True}
    api(
        "configuration.import",
        format="json",
        source=(HOME / "plantilla.json").read_text(),
        rules={
            "template_groups": {"createMissing": True},
            "templates": rule,
            "items": rule,
            "triggers": rule,
        },
    )
    return api("template.get", filter={"host": ["SOCL local"]})[0]["templateid"]


def host(api, name, groupid, templateid=None):
    result = api("host.get", filter={"host": [name]}, selectInterfaces="extend")
    if result:
        return result[0]
    options = {
        "host": name,
        "groups": [{"groupid": groupid}],
        "tags": [
            {"tag": "dominio", "value": "infraestructura" if name == INFRA else "observacion"}
        ],
    }
    if templateid:
        options["templates"] = [{"templateid": templateid}]
    else:
        options["interfaces"] = [
            {"type": 1, "main": 1, "useip": 1, "ip": "127.0.0.1", "dns": "", "port": "10050"}
        ]
    api("host.create", **options)
    return api("host.get", filter={"host": [name]}, selectInterfaces="extend")[0]


def infrastructure(api, machine):
    hostid = machine["hostid"]
    interfaceid = machine["interfaces"][0]["interfaceid"]
    known = {item["key_"] for item in api("item.get", hostids=[hostid], output=["key_"])}
    for key, name in WATCH.items():
        percentage = key.startswith(("system.cpu", "vfs.fs"))
        if key not in known:
            api(
                "item.create",
                hostid=hostid,
                interfaceid=interfaceid,
                key_=key,
                name=name,
                type=0,
                value_type=0 if percentage or key == "socl.demora" else 3,
                delay="10s",
                history="7d",
                trends="30d",
                units="%"
                if percentage
                else "B"
                if key.startswith("vm.memory")
                else "s"
                if key == "socl.demora"
                else "",
            )
    sync_rules(api, hostid)


def provision():
    with session() as api:
        templateid = import_template(api)
        groupname = "SOCL / Laboratorio"
        groups = api("hostgroup.get", filter={"name": [groupname]})
        groupid = (
            groups[0]["groupid"]
            if groups
            else api("hostgroup.create", name=groupname)["groupids"][0]
        )
        host(api, HOST, groupid, templateid)
        machine = host(api, INFRA, groupid)
        infrastructure(api, machine)
        groupname = "SOCL / Consulta"
        groups = api("usergroup.get", filter={"name": [groupname]})
        gid = (
            groups[0]["usrgrpid"]
            if groups
            else api(
                "usergroup.create",
                name=groupname,
                hostgroup_rights=[{"id": groupid, "permission": 2}],
            )["usrgrpids"][0]
        )
        landing = "zabbix.php?action=latest.view&filter_set=1&hostids%5B%5D=" + machine["hostid"]
        users = api("user.get", filter={"username": ["visor-socl"]})
        if not users:
            api(
                "user.create",
                username="visor-socl",
                passwd=keys()["visor"],
                roleid="1",
                lang="es_ES",
                theme="dark-theme",
                usrgrps=[{"usrgrpid": gid}],
                url=landing,
            )
        elif users[0]["url"] != landing:
            api("user.update", userid=users[0]["userid"], url=landing)
        print("Zabbix · plantilla y cuentas configuradas")
    run("zabbix_server", "-R", "config_cache_reload")


def status():
    services = subprocess.run(
        ["systemctl", "is-active", *UNITS], capture_output=True, text=True
    ).stdout.splitlines()
    active = {name: state == "active" for name, state in zip(UNITS, services, strict=True)}
    version = (
        run("zabbix_server", "-V", capture_output=True).stdout.decode().splitlines()[0].split()[-1]
    )
    result = dict(
        available=False,
        connected=False,
        received_at=None,
        last_seq=None,
        url=WEB,
        error="Servicios de Zabbix detenidos",
        version=version,
        services=active,
    )
    try:
        if active["postgresql@16-main"]:
            value = sql("""SELECT x.value FROM hosts h JOIN items i USING(hostid)
                JOIN history_text x USING(itemid) WHERE h.host='SOCL-etapa4' AND i.key_='socl.snapshot'
                ORDER BY x.clock DESC, x.ns DESC LIMIT 1""")
            if value:
                sample = json.loads(value)
                result.update(
                    last_seq=sample["sample_seq"],
                    observed_at=sample["observed_at"],
                    received_at=sample["values"]["heartbeat"] * 1000,
                )
                ack = Path("/var/lib/socl-zabbix/acuse.json")
                if ack.exists() and json.loads(ack.read_bytes()) == [
                    sample["run_id"],
                    sample["sample_seq"],
                ]:
                    result["received_at"] = int(ack.stat().st_mtime * 1000)
        if all(active.values()):
            with socket.create_connection(("127.0.0.1", 10051), timeout=1):
                pass
            req = urllib.request.Request(URL, method="HEAD")
            with urllib.request.build_opener(urllib.request.ProxyHandler({})).open(
                req, timeout=2
            ) as r:
                result["available"] = r.status == 200
            result["error"] = "Sin métricas recientes"
            if result["received_at"] and -5 <= time.time() - sample["values"]["heartbeat"] <= 30:
                result.update(connected=result["available"], error=None)
    except (OSError, RuntimeError, KeyError, ValueError):
        result["error"] = "Comprobación local de Zabbix incompleta"
    return result


def wait_for(fn, label, timeout=35):
    limit = time.monotonic() + timeout
    while time.monotonic() < limit:
        if result := fn():
            return result
        time.sleep(1)
    raise RuntimeError("Tiempo agotado al comprobar " + label)


def check_live():
    """Contrastar un corte del host de laboratorio con los dependientes de la API de consulta."""
    with session(viewer=True) as api:

        def same_sample():
            items = {
                i["key_"]: i
                for i in api(
                    "item.get", host=HOST, output=["key_", "state", "lastclock", "lastvalue"]
                )
            }
            master = items["socl.snapshot"]
            if (
                len(items) != 44
                or not master["lastvalue"]
                or any(v["state"] != "0" for v in items.values())
            ):
                return None
            sample = json.loads(master["lastvalue"])
            if not -5 <= time.time() - sample["values"]["heartbeat"] <= 30:
                return None
            for key in FIELDS | META:
                item = items["socl." + key]
                if item["lastclock"] != master["lastclock"]:
                    return None
                if key in META:
                    if item["lastvalue"] != str(sample[key]):
                        return None
                elif float(item["lastvalue"]) != sample["values"][key]:
                    return None
            return dict(
                host=HOST,
                last_seq=sample["sample_seq"],
                observed_at=sample["observed_at"],
                items=len(items),
                verified=len(FIELDS),
                context=len(META),
                mismatches=0,
            )

        result = wait_for(same_sample, "la concordancia de los 43 dependientes", 20)
        services = api("item.get", host=INFRA, output=["key_", "state", "lastclock", "lastvalue"])
        result["infrastructure"] = {
            i["key_"]: i["lastvalue"] for i in services if i["state"] == "0" and int(i["lastclock"])
        }
        return result


def validate():
    """Host independiente y efímero. Nunca modifica el host enlazado a la misión."""
    sys.path.insert(0, str(HOME.parent))
    from zabbix.sender import send

    name = "SOCL-test-" + secrets.token_hex(5)
    data = dict.fromkeys(FIELDS, 0)
    data.update(
        integrity_known=1,
        integrity_ok=1,
        snapshot_valid=1,
        counters_complete=1,
        control_alive=1,
        nandu_alive=1,
        enlace_alive=1,
        clock_alive=1,
        storage_free_bytes=2**32,
        tm_age_s=225,
        tm_total=179,
        tm_hz_real=0.25,
        tm_hz_mission=0.5,
    )
    sample = dict(
        schema="socl.metrics.v1",
        exercise=True,
        archive_id=secrets.token_hex(16),
        run_id=secrets.token_hex(16),
        mission_ms=1797087960000,
        sample_seq=0,
        values=data,
    )
    with session() as api:
        tid = api("template.get", filter={"host": ["SOCL local"]})[0]["templateid"]
        gid = api("hostgroup.create", name=name)["groupids"][0]
        hid = None
        try:
            hid = host(api, name, gid, tid)["hostid"]
            run("zabbix_server", "-R", "config_cache_reload", capture_output=True)

            def emit():
                now = int(time.time())
                if now <= data["heartbeat"]:
                    return False
                sample["sample_seq"] += 1
                data["heartbeat"] = now
                sample["observed_at"] = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime(now))
                try:
                    send(sample, name, 10051)
                except (OSError, ValueError):
                    return False
                return True

            def checks():
                values = api("item.get", hostids=[hid], output=["key_", "lastvalue", "lastclock"])
                by_key = {v["key_"]: v for v in values}
                if len(values) != 44 or not all(int(v["lastclock"]) for v in values):
                    return False
                for key, actual in data.items():
                    if float(by_key["socl." + key]["lastvalue"]) != actual:
                        return False
                return True

            def problems():
                return [
                    t["description"]
                    for t in api("trigger.get", hostids=[hid], output=["description", "value"])
                    if t["value"] == "1"
                ]

            wait_for(emit, "primer acuse")
            for _ in range(2):
                time.sleep(2.4)
                wait_for(emit, "muestra LOS")
            wait_for(checks, "39 valores dependientes")
            if problems():
                raise RuntimeError("La pérdida prevista no debe generar alertas.")
            report = {"host": name, "campos": len(data), "los_prevista": True, "verificados": []}
            for field, abnormal, text in [
                ("integrity_ok", 0, "integridad fallida"),
                ("control_alive", 0, "procesos del simulador"),
                ("snapshot_valid", 0, "instantánea válida"),
                ("storage_free_bytes", 1024, "1 GiB"),
                ("link_unexpected_loss", 1, "cobertura prevista"),
                (None, None, "Sin publicaciones"),
            ]:
                if field:
                    prev = data[field]
                    data[field] = abnormal
                    if field == "link_unexpected_loss":
                        data["link_expected"] = 1
                    for _ in range(3):
                        time.sleep(2.2)
                        wait_for(emit, "publicación de prueba")

                def triggered(field=field, text=text):
                    trigger = next((p for p in problems() if text in p), None)
                    if not trigger and field and time.time() - data["heartbeat"] >= 5:
                        emit()
                    return trigger

                active = wait_for(triggered, text, 110 if not field else 35)
                if field:
                    data[field] = prev
                    data["link_expected"] = 0
                time.sleep(2.4)
                wait_for(emit, "publicación de recuperación")
                wait_for(lambda: not problems(), "recuperación", 45)
                report["verificados"].append({"problema": active, "recuperado": True})
            print(json.dumps(report, ensure_ascii=False))
        finally:
            if hid:
                api("host.delete", _ids=[hid])
            api("hostgroup.delete", _ids=[gid])


if __name__ == "__main__":
    if Path("/etc/socl/entorno").read_text().strip() != "SOCL-Lab-v1":
        raise SystemExit(1)
    if sys.argv[1] == "instalar":
        configure()
        provision()
    elif sys.argv[1] == "estado":
        print(json.dumps(status(), ensure_ascii=False))
    elif sys.argv[1] in ("credenciales", "credenciales-admin"):
        role = "visor" if sys.argv[1] == "credenciales" else "admin"
        print(role + "-socl", keys()[role])
    elif sys.argv[1] == "validar":
        validate()
    elif sys.argv[1] == "comprobar":
        print(json.dumps(check_live(), ensure_ascii=False))
