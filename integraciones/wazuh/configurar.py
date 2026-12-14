"""Instalación declarativa local. Sólo se ejecuta offline con los servicios detenidos."""

import json
import os
import secrets
import shutil
import subprocess
from pathlib import Path

import bcrypt
import yaml

SECRETO = Path("/etc/socl/wazuh")
REPO = Path("/opt/socl/wazuh")
OPEN = Path("/etc/wazuh-indexer")
DASH = Path("/etc/wazuh-dashboard")
API = Path("/var/ossec/api/configuration")
BEAT = Path("/etc/filebeat")
LECTOR = "socl_lector"
WRITER = "socl_filebeat"
INVENTARIO = "socl_inventario"


def escribir(destino, valor, grupo="root", usuario="root"):
    if isinstance(valor, Path):
        valor = valor.read_text()
    elif not isinstance(valor, str):
        valor = yaml.safe_dump(valor, sort_keys=False)
    temporal = destino.with_suffix(destino.suffix + ".nuevo")
    temporal.write_text(valor)
    shutil.chown(temporal, user=usuario, group=grupo)
    temporal.chmod(0o600 if grupo == "root" else 0o640)
    temporal.replace(destino)


def leer(ruta):
    return yaml.safe_load(ruta.read_text())


def ejecutar(*args):
    subprocess.run(args, check=True, stderr=subprocess.PIPE if args[0] == "openssl" else None)


def identidades():
    caja = SECRETO / "claves.json"
    if not caja.exists():
        if Path("/var/lib/wazuh-indexer/nodes").exists():
            raise RuntimeError("Faltan las credenciales. Restaurar la copia coherente.")
        usuarios = ("admin", "kibanaserver", LECTOR, WRITER, "wazuh", "wazuh-wui", "cookie")
        claves = {u: secrets.token_hex(20) + "aZ9!" for u in usuarios}
        escribir(caja, json.dumps(claves))
    claves = json.loads(caja.read_text())
    if INVENTARIO not in claves:
        claves[INVENTARIO] = secrets.token_hex(20) + "aZ9!"
        escribir(caja, json.dumps(claves))
    return claves


def certificados():
    # Cada servidor tiene su par de claves, con la misma CA privada de este entorno.
    os.chdir(SECRETO)
    if not Path("root-ca.pem").exists():
        if Path("root-ca-key.pem").exists():
            raise RuntimeError("CA incompleta. Restaurar el certificado original.")
        ejecutar(
            "openssl",
            "req",
            "-x509",
            "-newkey",
            "rsa:3072",
            "-nodes",
            "-days",
            "3650",
            "-keyout",
            "root-ca-key.pem",
            "-out",
            "root-ca.pem",
            "-subj",
            "/O=SOCL/CN=SOCL Wazuh local",
        )
    config = SECRETO / "local.cnf"
    escribir(config, "subjectAltName=DNS:localhost,IP:127.0.0.1\nbasicConstraints=CA:FALSE\n")
    for nombre in ("admin", "indexer", "dashboard", "api", "manager"):
        if Path(f"{nombre}.pem").exists():
            continue
        ejecutar(
            "openssl",
            "req",
            "-new",
            "-newkey",
            "rsa:2048",
            "-nodes",
            "-keyout",
            f"{nombre}-key.pem",
            "-out",
            f"{nombre}.csr",
            "-subj",
            f"/O=SOCL/CN={nombre}",
        )
        ejecutar(
            "openssl",
            "x509",
            "-req",
            "-in",
            f"{nombre}.csr",
            "-days",
            "825",
            "-CA",
            "root-ca.pem",
            "-CAkey",
            "root-ca-key.pem",
            "-CAcreateserial",
            "-extfile",
            config,
            "-out",
            f"{nombre}.pem",
        )
    for carpeta, servicio in ((OPEN, "indexer"), (DASH, "dashboard")):
        certs = carpeta / "certs"
        grupo = f"wazuh-{servicio}"
        certs.mkdir(exist_ok=True)
        shutil.chown(certs, group=grupo)
        certs.chmod(0o750)
        for nombre in ("root-ca.pem", f"{servicio}.pem", f"{servicio}-key.pem"):
            escribir(certs / nombre, SECRETO / nombre, grupo)
    for nombre in ("root-ca.pem", "manager.pem", "manager-key.pem"):
        escribir(Path("/var/ossec/etc") / nombre, SECRETO / nombre, "wazuh")
    escribir(API / "ssl/server.key", SECRETO / "api-key.pem", "wazuh")
    escribir(API / "ssl/server.crt", SECRETO / "api.pem", "wazuh")
    escribir(BEAT / "socl-ca.pem", SECRETO / "root-ca.pem")


def indexer(claves):
    archivo = OPEN / "opensearch.yml"
    cfg = leer(archivo)
    cfg.pop("cluster.initial_master_nodes", None)
    cfg.update(
        {
            "network.host": "127.0.0.1",
            "http.port": 9200,
            "transport.port": 9300,
            "node.name": "socl",
            "discovery.type": "single-node",
            "node.store.allow_mmap": False,
            "plugins.security.authcz.admin_dn": ["CN=admin,O=SOCL"],
            "plugins.security.nodes_dn": ["CN=indexer,O=SOCL"],
            "plugins.security.audit.type": "internal_opensearch",
            "plugins.security.audit.config.disabled_rest_categories": [
                "AUTHENTICATED",
                "GRANTED_PRIVILEGES",
            ],
            "plugins.security.audit.config.disabled_transport_categories": [
                "AUTHENTICATED",
                "GRANTED_PRIVILEGES",
            ],
        }
    )
    escribir(archivo, cfg, "wazuh-indexer")
    opciones = OPEN / "jvm.options"
    if "-XX:ActiveProcessorCount=" not in opciones.read_text():
        escribir(opciones, opciones.read_text() + "\n-XX:ActiveProcessorCount=2\n", "wazuh-indexer")
    seguridad = OPEN / "opensearch-security"
    ruta = seguridad / "internal_users.yml"
    usuarios = {"_meta": leer(ruta)["_meta"]}
    for nombre in ("admin", "kibanaserver", LECTOR, WRITER, INVENTARIO):
        usuarios[nombre] = {
            "hash": bcrypt.hashpw(claves[nombre].encode(), bcrypt.gensalt(12)).decode(),
            "reserved": True,
            "backend_roles": ["admin"] if nombre == "admin" else [],
        }
    escribir(ruta, usuarios, "wazuh-indexer")
    roles, mapas = seguridad / "roles.yml", seguridad / "roles_mapping.yml"
    permisos, relaciones = leer(roles), leer(mapas)
    relaciones.pop("own_index", None)
    permisos[LECTOR] = {
        "cluster_permissions": [
            "cluster_composite_ops_ro",
            "cluster:monitor/main",
            "cluster:monitor/health",
        ],
        "index_permissions": [
            {
                "index_patterns": [
                    "wazuh-alerts-4.x-*",
                    "wazuh-statistics-*",
                    "wazuh-monitoring-*",
                    ".kibana*",
                ],
                "allowed_actions": ["read", "indices:admin/mappings/get", "indices:admin/get"],
            }
        ],
        "tenant_permissions": [
            {"tenant_patterns": ["global_tenant"], "allowed_actions": ["kibana_all_read"]}
        ],
    }
    permisos[WRITER] = {
        "cluster_permissions": ["cluster:monitor/main", "indices:data/write/bulk*"],
        "index_permissions": [
            {
                "index_patterns": ["wazuh-alerts-4.x-*"],
                "allowed_actions": [
                    "create_index",
                    "indices:data/write/index*",
                    "indices:data/write/bulk*",
                    "indices:admin/mapping/put",
                ],
            }
        ],
    }
    # El binario activa su conector interno incluso con syscollector deshabilitado.
    permisos[INVENTARIO] = {
        "cluster_permissions": [
            "cluster:monitor/main",
            "cluster:monitor/health",
            "cluster:monitor/state",
            "indices:admin/template/get",
            "indices:admin/index_template/put",
            "indices:admin/index_template/get",
            "indices:data/write/bulk*",
        ],
        "index_permissions": [
            {
                "index_patterns": ["wazuh-states-inventory-*"],
                "allowed_actions": ["manage", "read", "index"],
            }
        ],
    }
    auditoria = seguridad / "audit.yml"
    ajustes = leer(auditoria)
    ajustes["config"]["audit"]["log_request_body"] = False
    escribir(auditoria, ajustes, "wazuh-indexer")
    for nombre in (LECTOR, WRITER, INVENTARIO):
        relaciones[nombre] = {"users": [nombre]}
    if "socl_saml_domain" in leer(seguridad / "config.yml")["config"]["dynamic"]["authc"]:
        relaciones[LECTOR]["backend_roles"] = ["wazuh-lectura"]
    escribir(roles, permisos, "wazuh-indexer")
    escribir(mapas, relaciones, "wazuh-indexer")


def dashboard(claves):
    archivo = DASH / "opensearch_dashboards.yml"
    cfg = leer(archivo)
    cfg.update(
        {
            "server.host": "127.0.0.1",
            "server.port": 18443,
            "opensearch.hosts": ["https://127.0.0.1:9200"],
            "opensearch.ssl.verificationMode": "full",
            "opensearch_security.cookie.secure": True,
            "opensearch_security.cookie.password": claves["cookie"],
            "opensearch_security.readonly_mode.roles": ["kibana_read_only"],
        }
    )
    cfg.pop("opensearch.password", None)
    cfg.pop("opensearch.username", None)
    escribir(archivo, cfg, "wazuh-dashboard")
    for nombre, valor in (("username", "kibanaserver"), ("password", claves["kibanaserver"])):
        subprocess.run(
            [
                "runuser",
                "-u",
                "wazuh-dashboard",
                "--",
                "env",
                "OPENSEARCH_DASHBOARDS_PATH_CONF=/etc/wazuh-dashboard",
                "/usr/share/wazuh-dashboard/bin/opensearch-dashboards-keystore",
                "add",
                f"opensearch.{nombre}",
                "--stdin",
                "--force",
                "--silent",
            ],
            cwd="/usr/share/wazuh-dashboard",
            input=valor.encode(),
            check=True,
        )
    (DASH / "opensearch_dashboards.keystore").chmod(0o600)
    base = Path("/usr/share/wazuh-dashboard/data/wazuh")
    for carpeta in (base, base / "config"):
        carpeta.mkdir(exist_ok=True)
        shutil.chown(carpeta, user="wazuh-dashboard", group="wazuh-dashboard")
        carpeta.chmod(0o750)
    plugin = {
        "hosts": [
            {
                "default": {
                    "url": "https://127.0.0.1",
                    "port": 55000,
                    "username": "wazuh-wui",
                    "password": claves["wazuh-wui"],
                    "run_as": True,
                }
            }
        ],
        "wazuh.updates.disabled": True,
        "checks.fields": False,
        "cron.statistics.status": False,
        "wazuh.monitoring.enabled": False,
    }
    escribir(base / "config/wazuh.yml", plugin, "wazuh-dashboard", "wazuh-dashboard")


def manager(claves):
    for nombre, dato in (("username", INVENTARIO), ("password", claves[INVENTARIO])):
        subprocess.run(
            ["/var/ossec/bin/wazuh-keystore", "-f", "indexer", "-k", nombre],
            input=dato.encode(),
            check=True,
            stdout=subprocess.DEVNULL,
        )
    ejecutar("usermod", "-aG", "socl-read", "wazuh")
    escribir(
        API / "api.yaml",
        {"host": ["127.0.0.1"], "port": 55000, "https": {"enabled": True}},
        "wazuh",
    )
    carpeta = Path("/var/ossec/etc")
    escribir(carpeta / "ossec.conf", REPO / "ossec.xml", "wazuh")
    for archivo in ("reglas.xml", "reglas_salud.xml", "reglas_identidad.xml"):
        escribir(carpeta / "rules" / archivo, REPO / archivo, "wazuh")
    escribir(
        carpeta / "local_internal_options.conf",
        "logcollector.loop_timeout=1\nlogcollector.vcheck_files=5\nmonitord.keep_log_days=7\n",
        "wazuh",
    )
    ejecutar("/var/ossec/framework/python/bin/python3", "-B", REPO / "rbac.py")
    if (
        "socl_saml_domain"
        in leer(OPEN / "opensearch-security/config.yml")["config"]["dynamic"]["authc"]
    ):
        ejecutar("/var/ossec/framework/python/bin/python3", "-B", REPO / "rbac.py", "--saml")
    for demonio in ("wazuh-analysisd", "wazuh-logcollector", "wazuh-remoted"):
        ejecutar(f"/var/ossec/bin/{demonio}", "-t")


def filtro_filebeat():
    # La política seccomp de Filebeat 7.10 devuelve EPERM a clone3 en glibc 2.39.
    # Desde el primer hilo, ENOSYS indica a glibc que debe usar clone. El filtro
    # propio de Filebeat sigue activo y el cambio afecta sólo a esta unidad.
    if Path("/etc/socl/entorno").read_text().strip() != "SOCL-Lab-v1":
        raise SystemExit("Entorno incorrecto.")
    folder = Path("/etc/systemd/system/filebeat.service.d")
    folder.mkdir(exist_ok=True)
    # rseq tampoco forma parte de la lista permitida por esta versión.
    escribir(
        folder / "socl.conf",
        "[Service]\nSystemCallFilter=~clone3:ENOSYS\n"
        "Environment=GLIBC_TUNABLES=glibc.pthread.rseq=0\n",
    )
    ejecutar("systemctl", "daemon-reload")


def filebeat(claves):
    filtro_filebeat()
    cfg = {
        "filebeat.inputs": [
            {
                "type": "log",
                "paths": ["/var/ossec/logs/alerts/alerts.json"],
                "fields": {"index_prefix": "wazuh-alerts-4.x-"},
                "scan_frequency": "2s",
                "close_renamed": True,
            }
        ],
        "setup.ilm.enabled": False,
        "setup.template.enabled": False,
        "output.elasticsearch": {
            "hosts": ["https://127.0.0.1:9200"],
            "ssl.certificate_authorities": [str(BEAT / "socl-ca.pem")],
            "username": WRITER,
            "password": claves[WRITER],
            "pipeline": "socl-wazuh-alerts",
            "index": "wazuh-alerts-4.x-%{+yyyy.MM.dd}",
        },
        "monitoring.enabled": False,
    }
    escribir(BEAT / "filebeat.yml", cfg)
    ejecutar("filebeat", "test", "config")


if __name__ == "__main__":
    if Path("/etc/socl/entorno").read_text().strip() != "SOCL-Lab-v1":
        raise SystemExit("Entorno incorrecto.")
    os.umask(0o077)
    SECRETO.mkdir(exist_ok=True, mode=0o700)
    credenciales = identidades()
    certificados()
    indexer(credenciales)
    dashboard(credenciales)
    manager(credenciales)
    filebeat(credenciales)
