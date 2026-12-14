"""Se ejecuta exclusivamente como PID 1 en el namespace nuevo de linux_restaurar.sh."""

import json
import os
import pwd
import shutil
import socket
import sqlite3
import subprocess
import sys
import time
from pathlib import Path

stage = "aislamiento"


def require(condition):
    if not condition:
        raise RuntimeError(stage)


def run(*args, **options):
    return subprocess.run(args, capture_output=True, check=True, timeout=90, **options).stdout


def mount(source, target, readonly=True):
    run("mount", "--bind", source, target)
    if readonly:
        run("mount", "-o", "remount,bind,ro", target)


def isolate(work):
    global stage
    require(os.getpid() == 1 and os.geteuid() == 0)
    require(work.parent == Path("/var/tmp") and work.name.startswith("socl-recuperar."))
    require(Path("/etc/socl/entorno").read_text().strip() == "SOCL-Lab-v1")
    require(socket.if_nameindex() == [(1, "lo")])
    socket.sethostname("socl-prueba")
    run("ip", "link", "set", "lo", "up")
    root = work / "sistema"
    root.mkdir(mode=0o755)
    root.chmod(0o755)
    # El directorio exterior de mktemp es 0700. Los padres implícitos del
    # archivo (/etc, /var, /var/lib) deben ser transitables por cada demonio.
    os.umask(0o022)
    stage = "extraccion"
    run("tar", "-xzpf", "-", "--numeric-owner", "--acls", "--xattrs", "-C", root, stdin=sys.stdin)
    require((root / "etc/socl/entorno").read_text().strip() == "SOCL-Lab-v1")
    stage = "versiones"
    expected = (root / "socl-versiones.tsv").read_bytes()
    packages = [line.split("\t")[0] for line in expected.decode().splitlines()]
    require(
        len(packages) == 10
        and expected == run("dpkg-query", "-W", "-f=${Package}\\t${Version}\\n", *packages)
    )
    stage = "raiz_privada"
    # Los paquetes son inmutables durante el ensayo. Los datos y complementos
    # mutables de /usr provienen del tar, nunca de la instalación en servicio.
    recovered = work / "usuario"
    (root / "usr").rename(recovered)
    # El Indexer consulta FileStore para el dispositivo que contiene sus datos.
    # / debe figurar como punto de montaje dentro de su propio /proc.
    mount(root, root, readonly=False)
    (root / "etc/mtab").symlink_to("/proc/self/mounts")
    for directory in (
        "usr",
        "dev",
        "dev/shm",
        "proc",
        "run",
        "tmp",
        "var/tmp",
        "var/log",
        "var/cache",
        "var/lib/nginx",
        "var/lib/php/sessions",
        "run/php",
        "root",
        "home",
    ):
        (root / directory).mkdir(parents=True, exist_ok=True)
    mount("/usr", root / "usr")
    for folder in (
        "share/wazuh-dashboard/config",
        "share/wazuh-dashboard/data",
        "share/filebeat/module/wazuh",
    ):
        mount(recovered / folder, root / "usr" / folder, readonly=False)
    for directory in ("bin", "sbin", "lib", "lib64"):
        (root / directory).symlink_to("usr/" + directory)
    for file in (
        "passwd",
        "group",
        "ld.so.cache",
        "nsswitch.conf",
        "ssl/openssl.cnf",
        "services",
        "protocols",
        "localtime",
        "os-release",
        "mime.types",
        "host.conf",
        "hostname",
    ):
        src = Path("/etc") / file
        if src.is_file():
            shutil.copyfile(src, root / "etc" / file)
    shutil.copytree("/etc/alternatives", root / "etc/alternatives", symlinks=True)
    (root / "etc/hosts").write_text(
        "127.0.0.1 localhost " + socket.gethostname() + "\n::1 localhost\n"
    )
    run("mount", "-t", "proc", "-o", "ro,nosuid,nodev,noexec", "proc", root / "proc")
    for device in ("null", "zero", "urandom", "random", "full", "tty"):
        target = root / "dev" / device
        target.touch()
        mount("/dev/" + device, target, readonly=False)
    (root / "dev/fd").symlink_to("/proc/self/fd")
    for stream, fd in (("stdin", 0), ("stdout", 1), ("stderr", 2)):
        (root / "dev" / stream).symlink_to(f"/proc/self/fd/{fd}")
    for d in ("tmp", "var/tmp", "dev/shm", "var/lib/php/sessions"):
        (root / d).chmod(0o1777)
    os.chroot(root)
    os.chdir("/")
    os.environ.clear()
    os.environ.update(
        PATH="/usr/sbin:/usr/bin:/sbin:/bin",
        LANG="C.UTF-8",
        HOME="/root",
        TZ="UTC",
        PYTHONDONTWRITEBYTECODE="1",
    )
    for name, owner in (
        ("/var/log/wazuh-indexer", "wazuh-indexer"),
        ("/var/log/nginx", "root"),
        ("/var/log/zabbix", "zabbix"),
        ("/run/zabbix", "zabbix"),
        ("/run/postgresql", "postgres"),
        ("/var/log/postgresql", "postgres"),
        ("/var/log/filebeat", "root"),
        ("/run/wazuh-indexer", "wazuh-indexer"),
    ):
        folder = Path(name)
        folder.mkdir(exist_ok=True)
        user = pwd.getpwnam(owner)
        os.chown(folder, user.pw_uid, user.pw_gid)
    Path("/var/run").symlink_to("/run")
    require(not Path("/run/systemd/private").exists())
    sys.path[:0] = ["/opt/socl/zabbix", "/opt/socl/wazuh"]


def permissions(owner):
    entry = pwd.getpwnam(owner)
    return dict(
        user=entry.pw_uid, group=entry.pw_gid, extra_groups=os.getgrouplist(owner, entry.pw_gid)
    )


def start(*args, owner="root", cwd="/", **env):
    with open("/tmp/arranque.log", "ab") as log:
        return subprocess.Popen(
            args,
            **permissions(owner),
            cwd=cwd,
            stdin=subprocess.DEVNULL,
            stdout=log,
            stderr=subprocess.STDOUT,
            env={**os.environ, "HOME": cwd, **env},
        )


def wait(test, child=None, seconds=70):
    deadline = time.monotonic() + seconds
    while True:
        if child:
            require(child.poll() is None)
        try:
            result = test()
            if result:
                return result
        except (RuntimeError, OSError, subprocess.CalledProcessError, ValueError):
            pass
        require(time.monotonic() < deadline)
        time.sleep(0.6)


def port(number):
    with socket.create_connection(("127.0.0.1", number), timeout=1):
        return True


def zabbix():
    global stage
    from configurar import FIELDS, HOST, META, session

    stage = "postgresql"
    pg = "/usr/lib/postgresql/16/bin/"
    db = "/var/lib/postgresql/16/main"
    child = start(
        pg + "postgres",
        "-D",
        db,
        "-c",
        "config_file=/etc/postgresql/16/main/postgresql.conf",
        "-c",
        "listen_addresses=",
        owner="postgres",
        cwd=db,
    )

    def count():
        sql = """SELECT count(*) FROM hosts h JOIN items i USING (hostid)
        JOIN history_text x USING (itemid) WHERE h.host='SOCL-etapa4' AND i.key_='socl.snapshot'"""
        return int(run(pg + "psql", "-XqAt", "-d", "zabbix", "-c", sql, **permissions("postgres")))

    samples = wait(count, child, 25)
    stage = "php_nginx"
    php = start("php-fpm8.3", "-F")
    nginx = start("nginx", "-g", "daemon off;")
    wait(lambda: port(18081) and Path("/run/php/php8.3-fpm.sock").is_socket(), nginx, 15)
    require(php.poll() is None)
    stage = "zabbix_cuentas"
    infrastructure = None
    with session() as admin:
        if Path("/opt/socl/zabbix/vigilancia.py").is_file():
            from vigilancia import INFRA, WATCH

            recovered = admin("item.get", host=INFRA, output=["key_", "status"])
            infrastructure = {item["key_"] for item in recovered if item["status"] == "0"}
            require(set(WATCH) <= infrastructure)
            infrastructure = len(WATCH)
        accounts = len(admin("user.get", output=["userid"]))
        require(accounts >= 2)
    with session(viewer=True) as api:
        stage = "zabbix_series"
        items = {
            item["key_"]: item
            for item in api("item.get", host=HOST, output=["key_", "itemid", "value_type"])
        }
        master = items["socl.snapshot"]
        history = api(
            "history.get",
            history=4,
            itemids=[master["itemid"]],
            sortfield=["clock", "ns"],
            sortorder="DESC",
            limit=1,
        )[0]
        sample = json.loads(history["value"])
        at = int(history["clock"])
        for field in FIELDS | META:
            item = items["socl." + field]
            values = api(
                "history.get",
                history=int(item["value_type"]),
                itemids=[item["itemid"]],
                time_from=at,
                time_till=at,
                output=["value"],
            )
            if field in META:
                require(any(v["value"] == str(sample[field]) for v in values))
            else:
                require(any(float(v["value"]) == sample["values"][field] for v in values))
    stage = "zabbix_servidor"
    agent = start("zabbix_agentd", "-f", "-c", "/etc/zabbix/zabbix_agentd.conf")
    server = start("zabbix_server", "-f", "-c", "/etc/zabbix/zabbix_server.conf")
    wait(lambda: port(10051), server, 25)
    wait(lambda: port(10050), agent, 15)
    return {
        "postgresql": True,
        "server": True,
        "agent": True,
        "web_api": True,
        "accounts": accounts,
        "admin_login": True,
        "reader_login": True,
        "snapshots": samples,
        "infra_items": infrastructure,
        "verified_metrics": len(FIELDS),
        "verified_context": len(META),
        "sample_epoch": at,
    }


def wazuh(indexer):
    global stage
    from control import ALERTAS, local

    stage = "wazuh_indexer"

    def ready():
        health = local("/_cluster/health", usuario="admin-cert")
        if health["number_of_nodes"] == 1 and health["status"] in ("green", "yellow"):
            return health
        return None

    # Al arrancar responde en rojo mientras recupera los segmentos del disco.
    wait(ready, indexer, 95)
    stage = "wazuh_alertas"

    def read():
        result = local(ALERTAS + "/_count", "POST", {"query": {"term": {"rule.groups": "socl"}}})
        require(result["_shards"]["failed"] == 0)
        return result

    alerts = wait(read, indexer, 20)["count"]
    classification = None
    if Path("/opt/socl/wazuh/indice.py").is_file():
        from indice import MARCA, RUTA, SCRIPT, TIPOS

        stage = "wazuh_clasificacion"
        pipeline = local(RUTA, usuario="admin-cert")[RUTA.rsplit("/", 1)[1]]
        steps = [
            step["script"]
            for step in pipeline["processors"]
            if step.get("script", {}).get("tag") == MARCA
        ]
        require(len(steps) == 1 and steps[0]["source"] == SCRIPT)
        require(steps[0]["params"]["tipos"] == json.loads(json.dumps(TIPOS)))
        classification = MARCA
    stage = "wazuh_rbac"
    with sqlite3.connect("file:/var/ossec/queue/db/global.db?mode=ro", uri=True) as db:
        require(db.execute("PRAGMA quick_check").fetchone() == ("ok",))
    stage = "wazuh_dashboard"
    home = "/usr/share/wazuh-dashboard"
    dashboard = start(
        home + "/bin/opensearch-dashboards",
        owner="wazuh-dashboard",
        cwd=home,
        OPENSEARCH_DASHBOARDS_PATH_CONF="/etc/wazuh-dashboard",
    )
    stage = "wazuh_manager"
    manager = start("/var/ossec/bin/wazuh-control", "start")
    require(manager.wait(timeout=75) == 0)
    wait(
        lambda: local("/security/user/authenticate", "POST", usuario="wazuh", puerto=55000),
        seconds=45,
    )
    stage = "filebeat"
    run(
        "/usr/share/filebeat/bin/filebeat",
        "test",
        "output",
        "-c",
        "/etc/filebeat/filebeat.yml",
        "--path.home",
        "/usr/share/filebeat",
        "--path.config",
        "/etc/filebeat",
        "--path.data",
        "/var/lib/filebeat",
        "--path.logs",
        "/var/log/filebeat",
    )
    stage = "wazuh_dashboard"
    wait(lambda: local("/app/login", usuario=None, puerto=18443), dashboard, 65)
    stage = "wazuh_estado_final"

    def green():
        health = ready()
        return health if health and health["status"] == "green" else None

    health = wait(green, indexer, 30)
    return {
        "indexer": True,
        "cluster_status": health["status"],
        "alerts": alerts,
        "classification": classification,
        "manager_api": True,
        "dashboard": True,
        "filebeat_output": True,
        "admin_certificate": True,
        "reader_login": True,
        "global_db": True,
    }


def main(work):
    global stage
    isolate(work)
    stage = "wazuh_arranque"
    home = "/usr/share/wazuh-indexer"
    indexer = start(
        home + "/bin/opensearch",
        owner="wazuh-indexer",
        cwd=home,
        OPENSEARCH_HOME=home,
        OPENSEARCH_PATH_CONF="/etc/wazuh-indexer",
        OPENSEARCH_JAVA_HOME=home + "/jdk",
    )
    z = zabbix()
    w = wazuh(indexer)
    stage = "comprobacion_final"
    require(port(10051) and port(10050) and port(18081))
    print(json.dumps({"isolated": True, "wazuh": w, "zabbix": z}), flush=True)


if __name__ == "__main__":
    try:
        main(Path(sys.argv[1]))
    except Exception:
        print(stage, flush=True)
        sys.exit(1)
