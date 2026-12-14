"""Plantilla de importación JSON de Zabbix 7.0 y campos numéricos admitidos."""

import hashlib
import json
import uuid

NAME = "SOCL local"
KEY = "socl.snapshot"
FLAGS = {
    "integrity_known": "Resultado de integridad conocido",
    "integrity_ok": "Última comprobación de integridad satisfactoria",
    "snapshot_valid": "Instantánea de misión válida",
    "counters_complete": "Recuento por tipo completo",
    "clock_alive": "Servicio del reloj activo",
    "control_alive": "Proceso de control activo",
    "nandu_alive": "Proceso de nave activo",
    "enlace_alive": "Proceso de enlace activo",
    "motor_fault": "Fallo del motor",
    "link_expected": "Contacto previsto",
    "link_up": "Contacto actual",
    "link_unexpected_loss": "Pérdida de contacto imprevista",
    "alarm_active": "Alarma operativa activa",
}
RATES = {"tm_hz_real": "TM por segundo real", "tm_hz_mission": "TM por segundo de misión"}
FIELDS = {
    **FLAGS,
    **RATES,
    "heartbeat": "Hora de publicación UTC",
    "integrity_age_s": "Edad real de la verificación de integridad",
    "snapshot_age_s": "Edad real de la instantánea",
    "export_lag_s": "Demora real de la publicación",
    "rate": "Velocidad del ejercicio",
    "tm_age_s": "Edad de TM en segundos simulados",
    "db_bytes": "Tamaño lógico del archivo",
    "storage_free_bytes": "Espacio libre en el volumen",
    "events_total": "Eventos registrados",
    "tm_total": "TM recibida",
    "tm_received_delta": "TM recibida entre cortes",
    "failed_logins_total": "Accesos fallidos",
    "rejections_total": "Rechazos",
    "command_failures_total": "Órdenes fallidas",
    "ipc_failures_total": "Fallos de comunicación entre procesos",
    "unknown_events_total": "Eventos sin clasificar",
    "events_pending": "Eventos pendientes",
    "events_missed_total": "Eventos omitidos",
    "export_errors_total": "Errores de publicación",
    "los_total": "Pérdidas de contacto",
    "alarms_total": "Alarmas operativas",
    "processing_errors_total": "Errores de procesamiento",
    "real_interval_ms": "Intervalo real entre muestras",
    "mission_interval_ms": "Intervalo simulado entre muestras",
}
META = {
    "archive_id": "Origen seudónimo",
    "run_id": "Ejecución",
    "sample_seq": "Secuencia de la muestra",
    "mission_ms": "UTC simulada en milisegundos Unix",
}


def uid(label):
    digest = hashlib.sha256(("socl/7.0/" + label).encode()).digest()
    return uuid.UUID(bytes=digest[:16], version=4).hex


def dependent(field, name):
    text = field in ("archive_id", "run_id")
    item = dict(
        uuid=uid(field),
        name=name,
        type="DEPENDENT",
        key="socl." + field,
        delay="0",
        history="7d",
        trends="0" if text else "30d",
        value_type="CHAR" if text else "FLOAT" if field in RATES else "UNSIGNED",
        preprocessing=[
            {
                "type": "JSONPATH",
                "parameters": [("$." if field in META else "$.values.") + field],
            }
        ],
        master_item={"key": KEY},
    )
    for suffix, unit in (
        ("_bytes", "B"),
        ("_s", "s"),
        ("_interval_ms", "ms"),
        ("heartbeat", "unixtime"),
    ):
        if field.endswith(suffix):
            item["units"] = unit
    return item


def trigger(code, label, priority, expr):
    return dict(
        uuid=uid("trigger/" + code),
        name="SOCL · " + label,
        priority=priority,
        expression=expr.replace("@", "/" + NAME + "/socl."),
        tags=[
            {
                "tag": "dominio",
                "value": {
                    "link": "mision",
                    "service": "infraestructura",
                    "storage": "infraestructura",
                    "integrity": "integridad",
                }.get(code, "observacion"),
            }
        ],
    )


def template():
    master = dict(
        uuid=uid("master"),
        name="Muestra local del simulador",
        type="TRAP",
        key=KEY,
        allowed_hosts="127.0.0.1",
        delay="0",
        history="1d",
        trends="0",
        value_type="TEXT",
    )
    # En ausencia de muestras, sólo la regla de disponibilidad debe informar un problema.
    fresh = "nodata(@snapshot,60s)=0"
    three = fresh + " and count(@sample_seq,#3)=3 and last(@run_id)=last(@run_id,#3)"
    valid = three + " and min(@snapshot_valid,#3)=1"
    services = (
        " and min(@control_alive,#3)=1 and min(@nandu_alive,#3)=1"
        " and min(@enlace_alive,#3)=1 and min(@clock_alive,#3)=1 and max(@motor_fault,#3)=0"
    )
    intact = " and (last(@integrity_known)=0 or last(@integrity_ok)=1)"
    master["triggers"] = [
        trigger("missing", "Sin publicaciones durante 60 s", "AVERAGE", "nodata(@snapshot,60s)=1")
    ]
    triggers = [
        trigger(
            "integrity",
            "Verificación de integridad fallida",
            "HIGH",
            fresh + " and last(@integrity_known)=1 and last(@integrity_ok)=0",
        ),
        trigger(
            "service",
            "Revisar los procesos del simulador",
            "AVERAGE",
            three + intact + " and (max(@control_alive,#3)=0 or max(@nandu_alive,#3)=0"
            " or max(@enlace_alive,#3)=0 or max(@clock_alive,#3)=0 or min(@motor_fault,#3)=1)",
        ),
        trigger(
            "snapshot",
            "Sin instantánea válida de la misión",
            "WARNING",
            three + " and max(@snapshot_valid,#3)=0" + services + intact,
        ),
        trigger(
            "storage",
            "Menos de 1 GiB disponible",
            "WARNING",
            valid + " and max(@storage_free_bytes,#3)<1073741824",
        ),
        trigger(
            "link",
            "Revisar pérdida de contacto durante cobertura prevista",
            "WARNING",
            valid + services + intact + " and min(@link_expected,#3)=1 and max(@link_up,#3)=0"
            " and min(@link_unexpected_loss,#3)=1",
        ),
        trigger(
            "backlog",
            "Eventos pendientes de publicación durante más de 30 s",
            "WARNING",
            valid
            + services
            + intact
            + " and 0<min(@events_pending,#3) and 30<min(@export_lag_s,#3)",
        ),
    ]
    group = "Templates/SOCL"
    return {
        "zabbix_export": {
            "version": "7.0",
            "template_groups": [{"uuid": uid("group"), "name": group}],
            "templates": [
                {
                    "uuid": uid("template"),
                    "template": NAME,
                    "name": NAME,
                    "groups": [{"name": group}],
                    "items": [master, *(dependent(k, v) for k, v in (META | FIELDS).items())],
                }
            ],
            "triggers": triggers,
        }
    }


if __name__ == "__main__":
    print(json.dumps(template(), ensure_ascii=False, indent=2))
