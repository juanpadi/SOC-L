"""Plano local de comprobación del laboratorio, sin acceso a la misión."""

import base64
import contextlib
import http.client
import json
import ssl
import subprocess
import sys
import time
from datetime import datetime
from pathlib import Path

if __package__:
    from . import indice
else:
    import indice

SECRETO = Path("/etc/socl/wazuh")
LECTOR = "socl_lector"
ENTRADA = Path("/var/lib/socl/entrada/wazuh.jsonl")
ALERTAS = "/wazuh-alerts-4.x-*"
SERVICIOS = ("wazuh-indexer", "wazuh-manager", "filebeat", "wazuh-dashboard")


class ServicioNoDisponible(RuntimeError):
    """HTTP 503 de un servicio local autenticado por TLS."""


def claves():
    return json.loads((SECRETO / "claves.json").read_text())


def local(ruta, metodo="GET", datos=None, usuario=LECTOR, puerto=9200, aceptar=(200, 201)):
    tls = ssl.create_default_context(cafile=str(SECRETO / "root-ca.pem"))
    cabeceras = {"Content-Type": "application/json", "Accept": "application/json"}
    if puerto == 18443:
        cabeceras["osd-xsrf"] = "socl"
    if usuario == "admin-cert":
        tls.load_cert_chain(SECRETO / "admin.pem", SECRETO / "admin-key.pem")
    elif usuario:
        secreto = f"{usuario}:{claves()[usuario]}".encode()
        cabeceras["Authorization"] = "Basic " + base64.b64encode(secreto).decode()
    else:
        cabeceras["Accept"] = "text/html"
    with contextlib.closing(
        http.client.HTTPSConnection("127.0.0.1", puerto, timeout=3, context=tls)
    ) as c:
        c.request(
            metodo, ruta, headers=cabeceras, body=None if datos is None else json.dumps(datos)
        )
        respuesta = c.getresponse()
        if respuesta.status not in aceptar:
            error = ServicioNoDisponible if respuesta.status == 503 else RuntimeError
            raise error(
                f"Servicio local {puerto}, HTTP {respuesta.status} en {ruta.split('?')[0]}."
            )
        if puerto != 9200:
            return respuesta.status
        cuerpo = respuesta.read(2_000_000)
        return json.loads(cuerpo) if cuerpo else {}


def preparar_indices():
    plantilla = json.loads(Path("/var/cache/socl/wazuh/wazuh-template.json").read_text())
    plantilla["settings"]["index.number_of_shards"] = "1"
    # Durante el arranque el índice puede responder antes de admitir plantillas.
    # Sólo se repite este PUT idempotente, nunca el alta de políticas.
    for restantes in range(6, -1, -1):
        try:
            local("/_template/wazuh", "PUT", plantilla, "admin")
            break
        except ServicioNoDisponible:
            if not restantes:
                raise
            time.sleep(10)
    config = indice.pipeline(json.loads(indice.ORIGEN.read_text()))
    indice.verificar(local, config)
    local(indice.RUTA, "PUT", config, "admin")
    local(
        "/_template/socl-auditoria",
        "PUT",
        {"index_patterns": ["security-auditlog-*"], "settings": {"index.number_of_replicas": 0}},
        "admin",
    )
    # Un único nodo no tiene dónde asignar copias de los índices de gestión.
    internos = [
        ".opendistro-ism-config",
        ".opendistro-job-scheduler-lock",
        ".opendistro-ism-managed-index-history-*",
    ]
    expansion = {"index.auto_expand_replicas": "0-1"}
    local(
        "/_template/socl-interno",
        "PUT",
        {"index_patterns": internos, "settings": expansion},
        "admin-cert",
    )
    ruta = "/_plugins/_ism/policies/socl-semana"
    actual = local(ruta, usuario="admin", aceptar=(200, 404))
    if "_seq_no" not in actual:
        politica = {
            "description": "SOCL. Siete días naturales por índice de alertas y auditoría.",
            "default_state": "conservar",
            "states": [
                {
                    "name": "conservar",
                    "actions": [],
                    "transitions": [
                        {"state_name": "retirar", "conditions": {"min_index_age": "7d"}}
                    ],
                },
                {"name": "retirar", "actions": [{"delete": {}}], "transitions": []},
            ],
            "ism_template": [
                {"index_patterns": ["wazuh-alerts-4.x-*", "security-auditlog-*"], "priority": 90}
            ],
        }
        local(ruta, "PUT", {"policy": politica}, "admin")

    for patron in internos:
        local(
            f"/{patron}/_settings?expand_wildcards=all&allow_no_indices=true&ignore_unavailable=true",
            "PUT",
            expansion,
            "admin-cert",
            aceptar=(200, 404),
        )
    # El primer índice de auditoría puede preceder al alta de la política.
    existentes = local(
        "/_plugins/_ism/explain/security-auditlog-*", usuario="admin", aceptar=(200, 404)
    )
    for nombre, ajuste in existentes.items():
        if nombre.startswith("security-auditlog-"):
            local(f"/{nombre}/_settings", "PUT", {"index.number_of_replicas": 0}, "admin")
            if not ajuste.get("policy_id"):
                local(f"/_plugins/_ism/add/{nombre}", "POST", {"policy_id": "socl-semana"}, "admin")


def preparar_visor():
    # Un lector no puede crear patrones de índice compartidos al iniciar sesión.
    # El instalador inicializa sólo los tres patrones consumidos por la extensión.
    for nombre in ("wazuh-alerts-*", "wazuh-monitoring-*", "wazuh-statistics-*"):
        ruta = "/api/saved_objects/index-pattern/" + nombre
        if local(ruta, usuario="admin", puerto=18443, aceptar=(200, 404)) == 404:
            datos = {"attributes": {"title": nombre, "timeFieldName": "timestamp", "fields": "[]"}}
            local(ruta, "POST", datos, "admin", puerto=18443)
    local(
        "/api/opensearch-dashboards/settings",
        "POST",
        {"changes": {"defaultIndex": "wazuh-alerts-*"}},
        "admin",
        puerto=18443,
    )


def buscar(filtros, limite=1, excluir=()):
    consulta = {
        "size": limite,
        "_source": [
            "timestamp",
            "rule.id",
            "data.kind",
            "data.seq",
            "data.archive_id",
            "data.socl_signal",
        ],
        "sort": [{"timestamp": {"order": "desc", "unmapped_type": "date"}}],
        "query": {"bool": {"filter": filtros, "must_not": excluir}},
    }
    resultados = local(
        ALERTAS + "/_search?allow_no_indices=true&ignore_unavailable=true", "POST", consulta
    )
    return [item["_source"] for item in resultados["hits"]["hits"]]


def ultima_entrada(ruta=ENTRADA):
    with ruta.open("rb") as f:
        f.seek(0, 2)
        f.seek(max(0, f.tell() - 65536))
        for linea in reversed(f.readlines()):
            if not linea.endswith(b"\n"):
                continue
            with contextlib.suppress(ValueError, TypeError, KeyError):
                evento = json.loads(linea)
                if (
                    isinstance(evento, dict)
                    and evento.get("socl_stream") == "socl.wazuh.v1"
                    and "test_id" not in evento
                    and evento["kind"] != "SOCL HEALTH"
                    and type(evento["seq"]) is int
                ):
                    return evento
    return {}


def estado():
    unidades = subprocess.run(
        ["systemctl", "is-active", *SERVICIOS], text=True, capture_output=True, timeout=3
    ).stdout.splitlines()
    servicios = dict.fromkeys(SERVICIOS, False)
    servicios.update(
        (clave, valor == "active") for clave, valor in zip(SERVICIOS, unidades, strict=False)
    )
    informe = {
        "available": False,
        "connected": False,
        "received_at": None,
        "last_seq": None,
        "input_seq": None,
        "url": "https://localhost:18443/",
        "error": None,
        "version": "4.14.11",
        "services": servicios,
    }
    try:
        if not all(servicios.values()):
            raise RuntimeError(
                "Detenido o iniciando: " + ", ".join(k for k, v in servicios.items() if not v)
            )
        local("/app/login", usuario=None, puerto=18443)
        informe["available"] = True
        local("/", usuario=None, puerto=55000, aceptar=(401,))
        entrada = ultima_entrada()
        informe["input_seq"] = entrada.get("seq")
        if entrada.get("observed_at"):
            informe["input_at"] = int(
                datetime.fromisoformat(entrada["observed_at"]).timestamp() * 1000
            )
        filtros = [{"term": {"rule.groups": "socl"}}]
        if entrada.get("archive_id"):
            filtros.append({"term": {"data.archive_id": entrada["archive_id"]}})
        alertas = buscar(filtros, excluir=[{"exists": {"field": "data.test_id"}}])
        if alertas:
            alerta = alertas[0]
            informe["received_at"] = int(
                datetime.fromisoformat(alerta["timestamp"]).timestamp() * 1000
            )
            informe["rule"] = alerta["rule"]["id"]
            if alerta["data"]["kind"] == "SOCL HEALTH":
                informe["sample_seq"] = int(alerta["data"]["seq"])
                alertas = buscar(
                    filtros,
                    excluir=[
                        {"exists": {"field": "data.test_id"}},
                        {"term": {"data.kind": "SOCL HEALTH"}},
                    ],
                )
            if alertas:
                informe["last_seq"] = int(alertas[0]["data"]["seq"])
        informe["connected"] = True
    except RuntimeError as exc:
        informe["error"] = str(exc)
    except (OSError, ValueError, TypeError, KeyError, http.client.HTTPException):
        informe["error"] = "No se pudo consultar la entrada, el índice o el servicio HTTPS local."
    return informe


if __name__ == "__main__":
    if Path("/etc/socl/entorno").read_text().strip() != "SOCL-Lab-v1":
        raise SystemExit("Entorno incorrecto.")
    if sys.argv[1:] == ["credenciales"]:
        print("Wazuh Dashboard   https://localhost:18443/")
        print("Usuario          " + LECTOR)
        print("Contraseña       " + claves()[LECTOR])
    elif sys.argv[1:] == ["estado"]:
        print(json.dumps(estado()))
    elif sys.argv[1:] == ["preparar"]:
        preparar_indices()
    elif sys.argv[1:] == ["visor"]:
        preparar_visor()
    else:
        raise SystemExit(2)
