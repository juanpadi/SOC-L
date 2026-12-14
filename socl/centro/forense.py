"""Autorización del puesto y cadena de custodia con el mismo libro firmado de misión."""

from copy import deepcopy
from hashlib import sha256

from integraciones.tierra.linux_forense import (
    CHANGES,
    EDIT,
    FILE,
    FILES,
    PRESERVE,
    RESTORE,
    SERVICE,
    SYSTEM,
)
from socl.avanzado.archivo import Forbidden, check, wall
from socl.avanzado.reglas import ROLES

INTEGRITY = {"CYB-01", "CYB-05"}
OUTAGE = {"CYB-02", "CYB-06"}


def commands(roles, course):
    roles = set(roles)
    code = course["spec"]["code"]
    if (
        not roles
        or not roles <= ROLES.keys()
        or (len(roles) > 1 and roles & {"observer", "director", "instructor", "security"})
    ):
        return ()
    allowed = SYSTEM
    if code in INTEGRITY:
        allowed += FILES
        if roles & {"analyst", "security"}:
            allowed += (PRESERVE,)
        if "ground" in roles:
            allowed += (RESTORE,)
    if code in OUTAGE and "ground" in roles:
        allowed += SERVICE
    return allowed


def report(state):
    code = state["course"]["spec"]["code"]
    return dict(
        incident="INC-" + state["run"],
        asset="terminal-aula",
        path=FILE if code in INTEGRITY else "/etc/estacion.conf" if code in OUTAGE else None,
        artifact=None,
        events=[],
        actions=[],
        run=state["run"],
    )


def publish(result, state, roles):
    course = state["course"]
    flags = course["flags"]
    data = result["course"]["range"]
    info = deepcopy(flags.get("forensics"))
    permitted = commands(roles, course) if not state["closed"] else ()
    receipt = deepcopy(flags.get("receipt"))
    if receipt and receipt["command"] not in permitted:
        receipt.pop("output", None)
    data["terminal"] = dict(
        commands=list(permitted), changes=[k for k in permitted if k in CHANGES], receipt=receipt
    )
    data["forensics"] = info


def start_record(ctrl, command, before):
    state = ctrl.s
    flags = state["course"]["flags"]
    evidence = flags.setdefault("forensics", report(state))
    actions = evidence["actions"]
    check(len(actions) < 500, "Se alcanzó el límite de intervenciones de la práctica.")
    return dict(
        id=f"L{len(actions) + 1:03}",
        command=command,
        by=ctrl.actor,
        started=wall(),
        seq=state["last"]["seq"],
        t=state["t"],
        before=before,
    )


def finish_record(
    ctrl, row, *, code=0, output="", after="", ok=True, status="Completada", pid=None
):
    flags = ctrl.s["course"]["flags"]
    row.update(code=code, after=after, ok=ok, finished=wall(), status=status, pid=pid)
    flags["forensics"]["actions"].append(row)
    flags["receipt"] = dict(row, output=output)
    ctrl.event("TIERRA", f"{row['id']} · {status} · {row['command']}", ref=row["id"])


def observe(ctrl, row):
    state = ctrl.s
    flags = state["course"]["flags"]
    evidence = flags.setdefault("forensics", report(state))
    if (
        row.get("evento")
        and row["regla"] == "550"
        and all(e["evento"] != row["evento"] for e in evidence["events"])
    ):
        evidence["events"].append(
            {k: row[k] for k in ("hora", "evento", "sha256", "regla", "referencia")}
        )
    artifact = row.get("preservada")
    if artifact:
        check(
            sha256(artifact["content"].encode("ascii")).hexdigest()
            == artifact["sha256"]
            == flags.get("changed", {}).get("sha256"),
            "La copia no coincide con la detección inicial.",
        )
        evidence["artifact"] = artifact
    flags["inspection"] = row["evento"]
    flags["readout"] = {
        "Integridad de presentación": "Coincide" if row["integra"] else "Diferente",
        "Huella SHA-256": row["sha256"],
        "Referencia de instalación": row["referencia"],
        "Wazuh FIM": row["regla"] or "Sin correlación",
        "Evento": row["evento"] or "—",
        "Hora de registro": row["hora"] or "—",
    }
    if artifact:
        flags["readout"]["Copia preservada"] = artifact["sha256"]
    if flags.get("renewed"):
        flags["readout"]["Continuidad"] = f"Nueva recepción · TM {flags['renewed']}."
    elif flags.get("repaired"):
        flags["readout"]["Continuidad"] = "Presentación íntegra. Esperá una nueva recepción."
    if (
        flags.get("protected")
        and not flags.get("repaired")
        and row["integra"]
        and row.get("fuente") == "directa"
        and row["regla"] == "550"
        and row["sha256"] == flags["changed"]["referencia"]
        and row["evento"]
        and row["evento"] != flags["changed"]["evento"]
        and evidence.get("artifact")
    ):
        flags["repaired"] = state["last"]["seq"]
        ctrl.marker("Restitución", fim=row["evento"], digest=row["sha256"])
        flags["readout"]["Continuidad"] = "Presentación íntegra. Esperá una nueva recepción."


def terminal(ctrl, roles, data):
    state = ctrl.s
    c = state["course"]
    f = c["flags"]
    cmd = data.get("command")
    ground = ctrl.network.ground
    if cmd not in commands(roles, c):
        raise Forbidden("Comando o función no autorizada para este puesto.")
    if cmd in CHANGES:
        check(data.get("confirm") is True, "Confirmá la intervención.")
    check(cmd == EDIT or data.get("edit") is None, "Edición no aplicable.")
    if cmd == EDIT:
        edit = data.get("edit")
        check(
            type(edit) is list
            and len(edit) == 2
            and type(edit[0]) is int
            and 1 <= edit[0] <= 512
            and isinstance(edit[1], str)
            and len(edit[1]) <= 160
            and edit[1].strip(" \t") == "client_max_body_size 2048;",
            "Indicá la línea y el valor de la directiva autorizada de la referencia.",
        )
    if cmd in (PRESERVE, RESTORE):
        check(
            f.get("protected") and not f.get("repaired"),
            "No hay un cambio pendiente de investigación.",
        )
        artifact = f.get("forensics", {}).get("artifact")
        if cmd == PRESERVE:
            check(not artifact, "La copia está preservada. Compará las huellas.")
        else:
            check(
                artifact and f["changed"]["sha256"] == artifact["sha256"],
                "Preservá la evidencia antes de restaurar.",
            )
            check(
                any(
                    r["field"] in ("Evidencia", "Escalamiento", "Acción autorizada")
                    and r["time"] >= c["wall"]
                    for r in c["records"]
                ),
                "Registrá el incidente en el expediente antes de restaurar.",
            )
    file_related = cmd in (*FILES, PRESERVE, RESTORE)
    receipt = start_record(ctrl, cmd, "Sin lectura")
    try:
        if file_related:
            before = ground.pantalla("estado")
            receipt["before"] = before["sha256"]
            if cmd in (PRESERVE, RESTORE):
                check(
                    before["sha256"] == f["changed"]["sha256"]
                    and before["evento"] == f["changed"]["evento"],
                    "Cambió el archivo desde la detección. Volvé a investigar.",
                )
        else:
            receipt["before"] = (
                "Servicio disponible" if ground.estado()["servicio"] else "Servicio sin confirmar"
            )
        result = ground.forense(
            ctrl.actor, cmd, confirm=data.get("confirm") is True, edit=data.get("edit")
        )
        receipt["before"] = result.get("before", receipt["before"])
        after = result.get(
            "after",
            "Servicio disponible" if ground.estado()["servicio"] else "Servicio sin confirmar",
        )
        code = result["code"]
        ok = code == 0 or (code == 1 and cmd.startswith(("diff ", "grep ")))
        status = "Completada" if ok else "El comando terminó con error"
        if cmd.startswith("diff ") and ok:
            status = "Hay diferencias" if code else "Archivos idénticos"
        if cmd.startswith("grep ") and ok:
            status = "Sin coincidencias" if code else "Coincidencia encontrada"
        if file_related:
            current = (
                ground.confirmar_presentacion() if cmd == RESTORE else ground.pantalla("estado")
            )
            after = current["sha256"]
            if cmd in (PRESERVE, RESTORE):
                observe(ctrl, before)
            observe(ctrl, current)
            if cmd == PRESERVE:
                ok = bool(current.get("preservada") and ok)
                status = "Copia preservada y cotejada" if ok else "No se confirmó la copia"
            if cmd == RESTORE:
                ok = bool(ok and f.get("repaired"))
                status = (
                    "Presentación restituida y detectada por FIM. Verificá una nueva TM."
                    if ok
                    else "Falta correlación FIM. Volvé a comprobar integridad."
                )
        finish_record(
            ctrl,
            receipt,
            code=code,
            after=after,
            output=result["output"],
            ok=ok,
            status=status,
            pid=result.get("pid"),
        )
    except (RuntimeError, OSError):
        finish_record(
            ctrl,
            receipt,
            code=-1,
            after="Sin confirmar",
            ok=False,
            status="Intervención sin confirmar. Verificá el activo antes de reintentar.",
        )
