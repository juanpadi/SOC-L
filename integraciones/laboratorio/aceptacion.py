"""Verificación de los productos en ejecución sin consultar la base de misión."""

import json
import subprocess
import time
from datetime import UTC, datetime

from integraciones.yamcs import servidor
from integraciones.yamcs.servidor.aceptacion import observar

from . import linux, procesos
from .puente import STATUS, read_status


def require(value, message):
    if not value:
        raise RuntimeError(message)


def live():
    require(procesos.running("puente"), "Iniciá el puente con Centro.cmd iniciar.")
    status = json.loads(STATUS.read_bytes())
    require(
        not status.get("error") and -5 <= time.time() - status["producer_at"] / 1000 <= 30,
        "Sin pulso de SOCL.",
    )
    require(status["delivered"]["sample"] == status["sample_seq"], "Falta el acuse de Linux.")
    require(status["delivered"]["events"] >= status["events_total"], "Faltan eventos por entregar.")
    apps = read_status()
    for name in ("wazuh", "zabbix"):
        require(
            apps[name].get("connected") and apps[name].get("available"), name + " sin confirmar."
        )
    require(servidor.estado()["connected"], "Yamcs desconectado.")
    return status


def wait_ready(timeout=75):
    deadline = time.monotonic() + timeout
    while True:
        try:
            return live()
        except (OSError, KeyError, ValueError, RuntimeError, subprocess.SubprocessError):
            if time.monotonic() >= deadline:
                raise
            time.sleep(2)


def verify():
    from .__main__ import service

    linux.check_guest()
    first = wait_ready()
    time.sleep(7)
    current = wait_ready()
    require(
        first["run_id"] == current["run_id"] and first["sample_seq"] < current["sample_seq"],
        "Pulso de misión detenido o ejecución distinta.",
    )
    report = {
        "utc": datetime.now(UTC).isoformat(),
        "samples": [first["sample_seq"], current["sample_seq"]],
        "events": current["delivered"]["events"],
        "skipped": current["delivered"]["missing"],
    }
    from integraciones import identidad

    if (identidad.BASE / "socl.key").exists():
        report["identidad"] = {
            "gestionado": procesos.running("identidad"),
            "disponible": identidad.ready(),
        }
        require(all(report["identidad"].values()), "Keycloak sin confirmar.")
    links = servidor.api("/api/links/socl", user="estado_socl")["links"]
    require(
        len(links) == 1
        and links[0]["type"] == "org.yamcs.tctm.FilePollingTmDataLink"
        and links[0]["status"] == "OK",
        "Enlaces de Yamcs fuera de perfil.",
    )
    require(
        servidor.api("/api/mdb/socl/commands?limit=1")["totalSize"] == 0,
        "El diccionario tiene mandos.",
    )
    for user in ("consulta", "estado_socl"):
        obj = servidor.api("/api/user", user=user)
        require(
            not obj["superuser"]
            and set(obj["systemPrivileges"])
            <= {"ReadLinks", "ReadEvents", "ReadAlarms", "GetMissionDatabase"}
            and all(p["type"] in {"ReadPacket", "ReadParameter"} for p in obj["objectPrivileges"]),
            "Permisos excesivos en Yamcs.",
        )
    yamcs = servidor.estado()
    require(
        yamcs["last_seq"]
        and yamcs["last_seq"] <= current["tm_total"]
        or yamcs["last_seq"]
        and yamcs["last_seq"] <= live()["tm_total"],
        "Falta recepción de Yamcs.",
    )
    require(
        yamcs["last_seq"] >= first["tm_total"]
        or yamcs["last_seq"] > (first["yamcs"]["last_seq"] or 0),
        "No avanza el archivo de Yamcs.",
    )
    report["yamcs"] = {"seq": yamcs["last_seq"], "commands": 0, "read_only": True}
    if (linux.BASE / "acceso-ensayo.json").exists() and current["tm_total"] == 180:
        report["yamcs"]["digest"] = observar(servidor.BASE)["sha256"]
    for app in ("wazuh", "zabbix"):
        item = json.loads(service(app, "estado", True).stdout)
        require(item["connected"] and all(item["services"].values()), "Servicio incompleto: " + app)
        report[app] = {
            key: item.get(key) for key in ("version", "last_seq", "received_at", "services")
        }
        if app == "wazuh":
            require(
                (item.get("input_seq") or 0) >= first["events_total"],
                "El registro de Wazuh está atrasado.",
            )
            report[app].update(input_seq=item["input_seq"], rule=item.get("rule"))
    zabbix = json.loads(service("zabbix", "comprobar", True).stdout)
    require(
        zabbix["verified"] == 39 and zabbix["context"] == 4 and not zabbix["mismatches"],
        "El último corte de Zabbix tiene diferencias.",
    )
    report["zabbix"].update(verified=zabbix["verified"], context=zabbix["context"])
    print(json.dumps(report, ensure_ascii=False, indent=2))
    return report


if __name__ == "__main__":
    verify()
