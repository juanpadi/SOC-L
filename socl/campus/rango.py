"""Efectos acotados a la presentación y la única copia asignada a este libro."""

from copy import deepcopy

from socl.avanzado.archivo import Forbidden, check, wall
from socl.centro import forense

from .programas import MODES

DEFENSIVE = {"SYS_QUERY", "TCS_ISOLATE", "TCS_SELECT", "FDIR_ACK", "PAY_STOP", "COMMS_SELECT"}
ACTIVE = {"CYB-01", "CYB-02", "CYB-03", "CYB-05", "CYB-06", "CYB-07", "CYB-08"}
TECH = {"ground", "analyst", "security"}
READ = {"controller", "engineer", "director", "instructor"} | TECH


class Range:
    def marker(self, kind, **data):
        s = self.s
        c = s["course"]
        c["markers"].append(dict(t=s["t"], seq=s["last"]["seq"], wall=wall(), kind=kind, **data))
        self.event("INSTRUCTOR", kind, private=True)

    def sample(self, dt):
        s = self.s
        c = s.get("course")
        if not c:
            return super().sample(dt)
        code = c["spec"]["code"]
        flags = c["flags"]
        if not c["armed"] and code in ACTIVE and s["t"] >= c["offset"] + 10:
            g = self.network.ground
            c["armed"] = True
            try:
                if code in {"CYB-01", "CYB-05"}:
                    report = g.pantalla("alterar" if code == "CYB-01" else "documentar")
                    if (
                        report["integra"]
                        or report["regla"] != "550"
                        or report["sha256"] == report["referencia"]
                    ):
                        raise RuntimeError("Sin evidencia de presentación.")
                    c["reference"] = s["last"]["values"]["TCS_BAT_A"]
                    flags.update(changed=report, protected=True)
                    self.marker(
                        "Cambio de presentación", fim=report["evento"], digest=report["sha256"]
                    )
                if code in {"CYB-02", "CYB-06"}:
                    g.indisponibilidad()
                    flags.update(before=s["last"]["seq"], lost=s.get("delivery", {}).get("lost", 0))
                    self.marker("Interrupción del receptor")
                if code == "CYB-03":
                    self.marker("Inicio de la observación de identidad")
                if code == "CYB-07":
                    g.observacion(False)
                    flags["gap"] = wall()
                    self.marker("Pausa de recolección del puesto")
                if code == "CYB-08":
                    flags.update(
                        before=s["last"]["seq"], original=s["stations"]["COR"]["maintenance"]
                    )
                    s["stations"]["COR"]["maintenance"] = True
                    self.marker("Cambio programado de estación")
                    self.event(
                        "ESTACIÓN",
                        "COR · mantenimiento · agenda administrativa de práctica",
                        ref="MNT-COR",
                    )
            except (RuntimeError, OSError, ValueError, KeyError):
                flags["failed"] = True
                self.marker("No se confirmó la intervención")
                self.event("CONTROL", "Práctica incompleta. Pausá y avisá a supervisión.", "warn")
        super().sample(dt)
        if (
            flags.get("protected")
            and flags.get("repaired")
            and s["last"]["seq"] > flags["repaired"]
        ):
            try:
                if self.network.ground.fuente() == "directa":
                    flags.update(protected=False, renewed=s["last"]["seq"])
                    flags["readout"]["Continuidad"] = (
                        f"Nueva recepción · TM {flags['renewed']}. Verificá capacidad."
                    )
                    self.marker("Primera muestra posterior a la restitución")
            except (RuntimeError, OSError):
                flags["readout"]["Continuidad"] = (
                    "Fuente sin confirmar. Se conserva la restricción."
                )
        if (
            code in {"CYB-02", "CYB-06"}
            and "before" in flags
            and "renewed" not in flags
            and s["delivery"]["lost"] > flags["lost"]
            and s["last"]["seq"] > flags["before"]
            and not s.get("interrupted")
        ):
            flags["renewed"] = s["last"]["seq"]
            self.marker("Recepción posterior al corte")

    def dispatch(self, c):
        flags = self.s.get("course", {}).get("flags", {})
        if (
            not c.get("uploaded")
            and (flags.get("protected") or flags.get("failed"))
            and c["code"] not in DEFENSIVE
        ):
            self.phase(
                c, "RECHAZADO", "Restricción temporal de supervisión. Sólo se admite protección."
            )
            return
        super().dispatch(c)

    def intervene(self, roles, d):
        s = self.s
        c = s["course"]
        f = c["flags"]
        op = d.get("operation")
        if op == "terminal":
            check(not s["closed"] and c["spec"]["code"] in ACTIVE, "Terminal fuera de práctica.")
            return forense.terminal(self, roles, d)
        if not set(roles) & READ or op not in ("inspect", "repair", "verify", "resume"):
            raise Forbidden("Intervención no disponible para la función asignada.")
        check(not s["closed"], "Libro cerrado.")
        g = self.network.ground
        code = c["spec"]["code"]
        check(code in ACTIVE, "Sin puesto de práctica técnica.")
        if op == "resume":
            if not set(roles) & TECH or code != "CYB-07":
                raise Forbidden("Recolección sin autorización.")
            check(
                f.get("gap") and not f.get("restart") and not g.estado()["activo"],
                "Falta evidencia de un corte vigente.",
            )
            check(
                any(r["field"] == "Evidencia" for r in c["records"]),
                "Registrá la evidencia y el intervalo.",
            )
            receipt = forense.start_record(self, op, "Recolección interrumpida")
            g.observacion(True)
            f["restart"] = wall()
            forense.finish_record(
                self,
                receipt,
                after="Suscripción reanudada",
                status="Comprobá una nueva sonda y ambos consumidores.",
            )
            self.marker("Restablecimiento del consumidor")
            self.event("PUESTO", "Recolección solicitada. Revisá la marca de la sonda.")
            return
        if op in ("inspect", "repair"):
            if code not in forense.INTEGRITY:
                raise Forbidden("Comprobación de presentación ajena a esta práctica.")
            if op == "repair":
                if c["spec"]["mode"] in MODES[2:]:
                    raise Forbidden(
                        "Usá la consola Linux con preservación e intervención separadas."
                    )
                if not set(roles) & TECH:
                    raise Forbidden("Intervención de Ingeniería terrestre o Seguridad requerida.")
                check(
                    f.get("protected")
                    and not f.get("repaired")
                    and f.get("inspection") == f["changed"]["evento"],
                    "Falta una comprobación vigente o no corresponde restaurar.",
                )
                check(
                    any(
                        r["field"] in ("Evidencia", "Decisión", "Acción autorizada")
                        for r in c["records"]
                    ),
                    "Registrá la intervención en el expediente.",
                )
            receipt = forense.start_record(
                self, op, f.get("changed", {}).get("sha256", "Sin lectura")
            )
            try:
                row = (
                    g.pantalla("estado")
                    if op == "inspect"
                    else g.pantalla("restaurar", actor=self.actor)
                )
            except (OSError, RuntimeError):
                forense.finish_record(
                    self,
                    receipt,
                    code=-1,
                    after="Sin confirmar",
                    ok=False,
                    status="Falta confirmación. Comprobá la integridad antes de reintentar.",
                )
                return
            forense.observe(self, row)
            if op == "repair":
                check(
                    row["integra"]
                    and row["sha256"] == f["changed"]["referencia"]
                    and row["regla"] == "550"
                    and row["evento"] != f["changed"]["evento"]
                    and f.get("repaired"),
                    "Sin evidencia de restauración.",
                )
            forense.finish_record(
                self,
                receipt,
                after=row["sha256"],
                status="Restitución registrada. Verificá nueva TM."
                if op == "repair"
                else "Inspección registrada",
            )
            self.event(
                "PUESTO", "Restitución registrada" if op == "repair" else "Inspección registrada"
            )
            return
        state = g.estado()
        check(
            c["armed"] and not f.get("failed") and not f.get("verified"),
            "La verificación no está disponible.",
        )
        check(
            state.get("activo")
            and state["servicio"]
            and not s.get("interrupted")
            and s["t"] - s["last"]["t"] <= 15,
            "Se requiere telemetría reciente en contacto.",
        )
        check(
            self.network.cursor == self.store.total
            and not self.network.failure
            and self.network.y.get("available"),
            "Esperá la conciliación con Yamcs.",
        )
        if code in {"CYB-01", "CYB-05"}:
            row = g.pantalla("estado")
            check(
                f.get("renewed")
                and row["integra"]
                and row["evento"] == f.get("inspection")
                and row.get("fuente") == "directa"
                and f["forensics"].get("artifact"),
                "Integridad posterior pendiente.",
            )
        if code in {"CYB-01", "CYB-06"}:
            v = s["last"]["values"]
            check(
                f.get("renewed")
                and v["TCS_BAT_ISO"]
                and not v["TCS_BAT_ON"]
                and v["TCS_BAT_A"] < 37
                and all(
                    k not in s["last"]["quality"]
                    for k in ("TCS_BAT_ISO", "TCS_BAT_ON", "TCS_BAT_A")
                ),
                "No se verificaron de forma conjunta la integridad y el margen operacional.",
            )
        if code in {"CYB-02", "CYB-06"}:
            z = state["zabbix"]
            check(
                f.get("renewed") and z["valid"] and z["value"] == 1 and not z["problem"],
                "No se confirmó la recuperación completa.",
            )
        if code == "CYB-07":
            check(
                f.get("restart")
                and state["sonda"] > f["restart"]
                and state["zabbix"]["valid"]
                and state["wazuh"]["agente"],
                "Todavía falta comprobar ambos consumidores.",
            )
        if code == "CYB-08":
            check(
                s["stations"]["COR"]["maintenance"] == f["original"]
                and s["last"]["station"] == "COR"
                and s["last"]["seq"] > f["before"],
                "Falta verificar el retorno de la estación.",
            )
        if code == "CYB-03":
            account = state.get("identidad", {})
            check(
                account.get("sessions") == 0
                and account.get("enabled") is False
                and account.get("logout_audit")
                and account.get("update_audit")
                and {"110725", "110747"} <= {r["rule"] for r in state["wazuh"]["alerts"]},
                "Evidencia de contención incompleta.",
            )
            self.marker("Auditoría de identidad contrastada", orders=len(s["commands"]))
        receipt = forense.start_record(self, op, "Comprobación pendiente")
        f["verified"] = s["last"]["seq"]
        forense.finish_record(
            self,
            receipt,
            after=f"TM {f['verified']}",
            status="Capacidad verificada. Revisión humana pendiente.",
        )
        self.marker("Verificación técnica")
        self.event(
            "PUESTO", f"Comprobación técnica en TM {f['verified']}. Revisión humana pendiente."
        )

    def presentation(self, result, s, roles):
        c = s["course"]
        if c["spec"]["code"] not in ACTIVE:
            return
        f = c["flags"]
        if c["spec"]["code"] in forense.INTEGRITY and "instructor" not in roles:
            try:
                source = self.network.ground.fuente()
            except (OSError, RuntimeError):
                source = None
            if source != "directa":
                last = deepcopy(s["last"])
                if source == "retenida":
                    last["values"]["TCS_BAT_A"] = c["reference"]
                else:
                    last["quality"]["TCS_BAT_A"] = "INVALID"
                result["last"] = last
        actions = []
        if not s["closed"] and set(roles) & READ:
            if c["spec"]["code"] in forense.INTEGRITY:
                actions.append(("inspect", "Comprobar integridad"))
            if set(roles) & TECH:
                if (
                    c["spec"]["code"] in forense.INTEGRITY
                    and not f.get("repaired")
                    and c["spec"]["mode"] not in MODES[2:]
                ):
                    actions.append(("repair", "Restituir presentación · asistida"))
                if c["spec"]["code"] == "CYB-07" and not f.get("restart"):
                    actions.append(("resume", "Reanudar recolección"))
            if not f.get("verified"):
                actions.append(("verify", "Verificar capacidad"))
        status = dict(f.get("readout", {}))
        if f.get("verified"):
            status["Comprobación técnica"] = "TM " + str(f["verified"])
        if f.get("failed"):
            status["Estado"] = "Intervención sin confirmar. Avisá a supervisión."
        result["course"]["range"] = dict(status=status, actions=actions)
        forense.publish(result, s, roles)
