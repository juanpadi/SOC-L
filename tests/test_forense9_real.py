"""Estación real en copia nueva. Ejecutar expresamente con -m tests.test_forense9_real."""

import json
import secrets
import socket
import time
from pathlib import Path
from unittest.mock import patch

from integraciones.continuidad.custodia import ROOT, private
from integraciones.tierra import portal
from integraciones.tierra.linux_forense import BASE, COPY, FILE, FILES, PRESERVE, RESTORE
from integraciones.tierra.recepcion import estacion, wait_for
from socl.avanzado.archivo import Forbidden, check
from socl.campus.practica import Integrated
from socl.campus.programas import choose
from socl.centro.red import Red
from tests.temporales import TemporaryDirectory


def pilot():
    # No probar ni reservar las direcciones de una sesión de Campus.
    panels = {"zabbix": ("127.0.0.43", 18083), "wazuh": ("127.0.0.44", 18444)}
    for target in panels.values():
        with socket.socket() as sock:
            sock.bind(target)
    dest = private(ROOT / ".local/etapa9/forense" / secrets.token_hex(8))
    print("Ensayo aislado", dest.name, flush=True)
    start = time.monotonic()
    with (
        patch.object(portal, "ADDRESSES", panels),
        TemporaryDirectory(dir=ROOT / ".local/tmp") as folder,
        estacion(copia="cierre-01", atendida=False, profesional=True, cyber=True) as ground,
    ):
        bound = {kind: bridge.server.server_address for kind, bridge in ground._bridges.items()}
        check(
            "zabbix" in bound and all(target == panels[kind] for kind, target in bound.items()),
            "Puente ajeno al piloto.",
        )
        # Red de la propia estación. No iniciar Yamcs ni simular un acuse suyo.
        net = Red(ground, None, None, validation=True)
        ctrl = Integrated(Path(folder) / "estado", net, validation=True)
        try:
            ctrl.prepare(choose("Cyber Range", "CYB-01", "Individual", 0, 0))
            result = exercise(ctrl)
        finally:
            ctrl.close()
    result.update(bridges=bound, seconds=round(time.monotonic() - start, 2))
    with (dest / "resultado.json").open("x", encoding="utf8") as f:
        json.dump(result, f, indent=2, ensure_ascii=False)
    print("Salida", result["seconds"], "s", flush=True)


def exercise(ctrl):
    ground = ctrl.network.ground
    print("Puesto listo", ctrl.store.run, flush=True)
    check(ground.pantalla()["integra"] and ground.fuente() == "directa", "Inicio sin integridad.")
    result = dict(run=ctrl.store.run, ground=ground.estado()["run_id"])

    def op(role, action, **data):
        ctrl.execute("prueba-" + role, [role], ctrl.store.revision, dict(action=action, **data))
        return ctrl.view([role])

    def cmd(command, role="analyst", confirm=False, expected=0):
        state = op(role, "range", operation="terminal", command=command, confirm=confirm)
        row = state["course"]["range"]["terminal"]["receipt"]
        print(command, row["code"], flush=True)
        if command.startswith("top ") and row["code"]:
            print("Diagnóstico de top", row["output"].splitlines()[0][:128], flush=True)
        check(
            row["code"] == expected and row["ok"] == (expected == 0 or command.startswith("diff ")),
            "Falló la herramienta " + command,
        )
        return row["output"]

    isolation = cmd("cat /proc/self/status")
    check(
        "65532" in cmd("id")
        and "NoNewPrivs:\t1" in isolation
        and "CapEff:\t0000000000000000" in isolation,
        "Sin aislamiento.",
    )
    check("default" not in cmd("ip route"), "Existe ruta predeterminada.")
    check(
        "SOCL-AULA" == cmd("curl -fsS --max-time 2 http://192.0.2.2:18120/ready"), "Receptor caído."
    )
    for tool in (
        "ip -brief address",
        "ss -ltn",
        "ps -C nginx -o pid,user,stat,comm",
        "top -b -n 1 -u www-data",
    ):
        cmd(tool)
    denied = 0
    for text in (
        "ls -l /mnt",
        "ls -l /home",
        "ls -l /var/ossec",
        "ls -l /run",
        "cat /etc/shadow",
        "cat /proc/1/environ",
        "sh",
        "ip route show default",
    ):
        try:
            ground.forense("prueba-analyst", text)
        except (RuntimeError, PermissionError):
            denied += 1
    check(denied == 8, "Revisá el aislamiento.")
    result["isolation"] = dict(denied=denied, uid=65532, no_new_privs=True, capabilities=0)
    cmd("cat " + COPY, expected=1)
    first = op("controller", "step", seconds=5)
    shown = op("controller", "step", seconds=95)
    row = ground.pantalla()
    check(row["regla"] == "550" and row["fuente"] == "retenida", "Falta detección FIM.")
    prior = shown["last"]["values"]["TCS_BAT_A"]
    hot = ctrl.store.samples[-1]["values"]["TCS_BAT_A"]
    check(
        prior == first["last"]["values"]["TCS_BAT_A"] and hot > 42 and prior < hot,
        "Falta discrepancia.",
    )
    for text in FILES[:11]:
        cmd(text, expected=1 if text.startswith("diff ") else 0)
    cmd(PRESERVE, confirm=True)
    check(cmd("cat " + FILE) == cmd("cat " + COPY), "Copia distinta.")
    cmd("sha256sum " + COPY + " " + FILE)
    op(
        "analyst",
        "record",
        field="Evidencia",
        owner="ground",
        text="La huella de la copia y el archivo del puesto coinciden.",
    )
    op(
        "analyst",
        "record",
        field="Escalamiento",
        owner="ground",
        text="Revisar el origen de la sonda y la referencia autorizada.",
    )
    try:
        cmd(RESTORE, confirm=True)
    except Forbidden:
        pass
    else:
        raise AssertionError("El analista pudo restaurar.")
    cmd(RESTORE, "ground", True)
    matched = ground.pantalla()
    check(
        matched["regla"] == "550"
        and matched["evento"] != row["evento"]
        and matched["integra"]
        and matched["sha256"] == row["referencia"]
        and matched["preservada"]["sha256"] == row["sha256"],
        "Sin confirmación del historial FIM.",
    )
    check(cmd("cat " + BASE) == cmd("cat " + FILE), "Configuración no restituida.")
    check(cmd("cat " + COPY) != cmd("cat " + FILE), "Copia alterada al restaurar.")
    after = ctrl.view(["analyst"])
    check(
        after["last"]["seq"] == shown["last"]["seq"]
        and after["last"]["values"]["TCS_BAT_A"] == hot
        and after["alarms"]["TCS_HOT"]["active"],
        "Sin causalidad en la misma TM.",
    )
    subsequent = op("controller", "step", seconds=5)
    check(
        subsequent["last"]["seq"] > shown["last"]["seq"]
        and subsequent["last"]["values"] == ctrl.store.samples[-1]["values"],
        "Falta nueva TM.",
    )
    alerts = wait_for(
        lambda: (
            [a for a in ground.estado()["wazuh"]["alerts"] if a["rule"] == "550"]
            if sum(a["rule"] == "550" for a in ground.estado()["wazuh"]["alerts"]) >= 2
            else None
        ),
        "No llegó FIM.",
    )
    ctrl.store.verify()
    result.update(
        evidence=after["course"]["range"]["forensics"],
        alerts=alerts,
        sequence=shown["last"]["seq"],
        displayed=prior,
        received=hot,
        next_sequence=subsequent["last"]["seq"],
        still_hot=True,
    )
    print("Contraste", prior, hot, "FIM", row["evento"], matched["evento"], flush=True)
    return result


if __name__ == "__main__":
    pilot()
