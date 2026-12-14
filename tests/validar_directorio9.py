"""Ensayo voluntario de IAM-01 a IAM-03. Requiere los archivos oficiales preparados."""

import json
import time
from contextlib import ExitStack
from sys import argv

from integraciones.directorio.puesto import Puesto
from integraciones.tierra.recepcion import estacion


def require(value, step):
    if not value:
        raise RuntimeError("Control sin confirmar en " + step)


def control_cyb03(ground):
    started = time.monotonic()

    def wait(rules):
        stop = time.monotonic() + 80
        while time.monotonic() < stop:
            observed = {str(row["rule"]) for row in ground.estado()["wazuh"]["alerts"]}
            if rules <= observed:
                return
            time.sleep(1)
        raise RuntimeError(f"Falta confirmar en Wazuh {sorted(rules - observed)}")

    before = ground.identidad("estado")
    require(before["sessions"] == 1 and before["enabled"], "sesión descartable")
    wait({"110725"})
    first = ground.identidad("revocar")
    require(not first["after"]["sessions"] and first["after"]["logout_audit"], "revocación")
    second = ground.identidad("suspender")
    require(not second["after"]["enabled"] and second["after"]["update_audit"], "inhabilitación")
    wait({"110725", "110747", "110748"})
    print(
        json.dumps(
            dict(
                cyb03="identidad",
                sesiones=[1, 0],
                habilitada=[True, False],
                reglas=[110725, 110747, 110748],
                segundos=round(time.monotonic() - started, 2),
            )
        ),
        flush=True,
    )


def run(ground=None):
    start = time.monotonic()
    domain = Puesto(ground)
    trace = []
    try:
        domain.start()
        while domain.status()["estado"] == "preparando" and time.monotonic() - start < 260:
            time.sleep(0.5)
        require(domain.status()["estado"] == "activo", "inicio de dominio")
        require(domain.status()["muestra"]["ldaps"], "TLS")
        startup = round(time.monotonic() - start, 2)
        print("Samba AD y Keycloak aislados, inicio", startup, flush=True)

        def op(action):
            packet = domain.run(action)
            report = packet["after"]
            if ground:
                require(report["emitido"] is not None, "entrega de métricas")
            trace.append(
                dict(op=action, **{k: v for k, v in report["muestra"].items() if k != "operacion"})
            )
            return packet["resultado"]

        require(op("ingresar")["autorizado"] and op("acceso")["lectura"], "ingreso inicial")
        require(not op("retirar")["grupo_keycloak"], "retirar grupo")
        residual = op("acceso")
        require(not residual["lectura"] and residual["token_activo"], "privilegio retirado")
        require(op("asignar")["grupo_keycloak"] and op("acceso")["lectura"], "reincorporar")
        require(not op("deshabilitar")["habilitado"], "suspender")
        require(not op("acceso")["lectura"], "cuenta restringida")
        require(not op("ingresar")["autorizado"], "ingreso rechazado")
        require(not op("revocar")["activo"], "revocación de sesión")
        require(op("habilitar")["habilitado"] and op("ingresar")["autorizado"], "recuperación")
        require(not op("interrumpir")["servicio"] and not trace[-1]["ldaps"], "caída")
        require(not op("acceso")["lectura"], "permisos tras caída")
        require(not op("ingresar")["autorizado"], "nuevo ingreso sin directorio")
        require(op("rescate")["rescate_local"], "acceso de emergencia")
        require(op("recuperar")["servicio"] and trace[-1]["ldaps"], "recuperar AD")
        require(op("ingresar")["autorizado"], "ingreso restaurado")
        require(op("restaurar")["servicio"] and op("ingresar")["autorizado"], "corte físico")
        require(not op("revocar")["activo"], "cierre")
        totals = op("auditoria")
        require(totals["inicios"] and totals["fallidos"] and totals["cambios"], "auditoría")
        if ground:
            limit = time.monotonic() + 75
            while time.monotonic() < limit:
                status = ground.estado()
                rule = any(str(e.get("rule")) == "110752" for e in status["wazuh"]["alerts"])
                actual = status["zabbix"]["metricas"]
                same = all(
                    actual.get(k) == int(trace[-1][k])
                    for k in ("ldaps", "lectura", "autenticaciones", "fallidos", "cambios")
                )
                if same and rule:
                    break
                time.sleep(1)
            require(rule, "Wazuh 110752")
            require(same, "Zabbix cinco valores")
    finally:
        final = domain.close()
    require(final["estado"] == "cerrado", "cierre del dominio")
    return dict(
        inicio_s=startup,
        total_s=round(time.monotonic() - start, 2),
        operaciones=len(trace),
        iam=["01", "02", "03"],
        observacion="Wazuh 110752 y Zabbix 5/5" if ground else "sin puente",
        ldaps=[
            trace[0]["ldaps"],
            next(e["ldaps"] for e in trace if e["op"] == "interrumpir"),
            trace[-1]["ldaps"],
        ],
        accesos=totals["inicios"],
        denegados=totals["fallidos"],
        samba=totals["autenticaciones_samba"],
        cambios=totals["cambios"],
        cerrado=True,
    )


if __name__ == "__main__":
    started = time.monotonic()
    with ExitStack() as stack:
        ground = None
        if argv[1:] == ["--con-estacion"]:
            ground = stack.enter_context(
                estacion("cierre-01", atendida=True, profesional=True, cyber=True)
            )
            print(
                "Aula con identidad efímera lista",
                round(time.monotonic() - started, 2),
                "s",
                flush=True,
            )
            control_cyb03(ground)
        elif argv[1:]:
            raise ValueError("Usá --con-estacion para contrastar Wazuh y Zabbix.")
        print(json.dumps(run(ground), ensure_ascii=False))
    print("Total con cierre", round(time.monotonic() - started, 2), "s")
