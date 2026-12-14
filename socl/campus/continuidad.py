"""Ejercicios sobre una única sesión de práctica. Jamás se reescriben muestras archivadas."""

from copy import deepcopy

from socl.avanzado.archivo import Forbidden, check, wall

CODES = {"CYB-04", "CYB-09", "CYB-10"}
TECH = {"controller", "engineer", "ground", "analyst", "security", "director"}
RESTORE = {"engineer", "ground", "director"}
RECOVERY = {"SYS_QUERY", "COMMS_SELECT", "PAY_STOP", "TCS_ISOLATE"}


def programs(Program):
    return {
        "CYB-04": Program(
            "Vigencia de telemetría",
            0,
            "Distinguir el último estado conocido de una observación utilizable para decidir.",
            "Recepción · TCS · reloj",
            "Secuencias, tiempos de generación y recepción, edad y calidad de cámara.",
            "Un corte puede dejar una orden sin comprobar.",
            "Se documentaron la discontinuidad, la calidad y una recepción posterior válida.",
            (("GAP", 10),),
        ),
        "CYB-09": Program(
            "Contraste de ingeniería",
            0,
            "Evaluar si la indicación de carga es apta para planificar.",
            "EPS · visualización de ingeniería",
            "Comparación de SOC, energía y capacidad en la misma trama y revisión de calibración.",
            "Una lectura equivocada compromete la reserva del plan.",
            "Presentación restituida, nueva recepción y coherencia energética contrastada.",
            participant="Control e Ingeniería de nave",
            allowed="Comparar fuentes, registrar la decisión y restituir la lectura con Ingeniería.",
        ),
        "CYB-10": Program(
            "Transferencia de guardia",
            0,
            "Preparar un relevo, coordinar la responsabilidad y conciliar las novedades del pase.",
            "Relevo · enlace · expediente",
            "Primer parte de Meridiano, responsable, cierre vinculado y parte actualizado con TM.",
            "Una responsabilidad ambigua puede producir intervenciones contradictorias.",
            "Pendiente resuelto por la función autorizada y relevo actualizado con nueva evidencia.",
            participant="Guardia saliente y entrante",
            allowed="Emitir el primer parte en Relevo, vigilar el enlace y acordar la continuación.",
        ),
    }


def _course(s):
    c = s.get("course")
    return c if c and c["spec"]["code"] in CODES else None


def _ready(s):
    last = s["last"]
    return s["previous"] == "contact" and s["t"] - last["t"] <= 15


class Continuity:
    def _mark(self, kind, **extra):
        s = self.s
        s["course"]["markers"].append(
            dict(kind=kind, t=s["t"], seq=s["last"]["seq"], wall=wall(), **extra)
        )
        self.event("INSTRUCTOR", kind, private=True)

    def call(self, env, op, payload):
        events, tx, values, quality = super().call(env, op, payload)
        c = _course(self.s)
        if c and c["spec"]["code"] == "CYB-04" and op == "tick" and tx:
            f = c["flags"]
            if "before" in f and "invalid" not in f and self.s["t"] >= self.s["down_until"]:
                # La excepción se inyecta antes de emitir. La recepción y su archivo la conservan.
                quality = dict(quality, TCS_CAM="INVALID")
        return events, tx, values, quality

    def sample(self, dt):
        s = self.s
        c = _course(s)
        if not c:
            return super().sample(dt)
        f = c["flags"]
        code = c["spec"]["code"]
        due = f.get("due") if code == "CYB-10" else c["offset"] + 10
        if code in ("CYB-04", "CYB-10") and due is not None and "before" not in f:
            due = f.get("deferred", due)
            if s["t"] >= due and not self.environment()["link"]:
                # Un hueco coincidente por completo con LOS no enseña una pérdida de recepción.
                f["deferred"] = due + 5
                for job in s["tasks"]:
                    if job["at"] == due and job["fault"] == "GAP" and not job["done"]:
                        job["at"] = f["deferred"]
                        break
                return super().sample(dt)
        if due is not None and s["t"] >= due and "before" not in f:
            c["armed"] = True
            f.update(before=s["last"]["seq"], index=len(c["records"]))
            self._mark("Inicio de contraste", channel="EPS_SOC" if code == "CYB-09" else "TM")
        super().sample(dt)
        last = s["last"]
        if "before" not in f or "renewed" in f or last["seq"] <= f["before"] or last["t"] != s["t"]:
            return
        if code == "CYB-04":
            if last["quality"].get("TCS_CAM") == "INVALID":
                if "invalid" not in f:
                    f["invalid"] = last["seq"]
                    self._mark("Canal no utilizable")
                return
            if "invalid" not in f or "TCS_CAM" in last["quality"]:
                return
        if code == "CYB-09":
            if not f.get("restored") or last["seq"] <= f["restored"]:
                return
            if set(last["quality"]) & {"EPS_SOC", "EPS_WH", "EPS_CAPACITY"}:
                return
            v = last["values"]
            if abs(v["EPS_SOC"] - 100 * v["EPS_WH"] / v["EPS_CAPACITY"]) > 0.01:
                return
        f["renewed"] = last["seq"]
        self._mark("Recepción apta para contraste")

    def apply(self, roles, d):
        c = _course(self.s)
        if (
            c
            and c["spec"]["code"] == "CYB-10"
            and d.get("action") == "record"
            and d.get("field") == "Cierre"
        ):
            f = c["flags"]
            if "index" in f and any(r["id"] == d.get("ref") for r in c["records"][f["index"] :]):
                check(
                    f.get("renewed") and _ready(self.s),
                    "Conciliá la recepción antes de cerrar el pendiente.",
                )
        super().apply(roles, d)
        s = self.s
        c = _course(s)
        if not c or c["spec"]["code"] != "CYB-10" or self.action != "handover" or s["closed"]:
            return
        f = c["flags"]
        if "due" not in f:
            f["due"] = s["t"] + 5 + c["offset"]
            s["tasks"].append(dict(at=f["due"], fault="GAP", done=False))
            self._mark("Primer relevo", by=self.actor)
        elif f.get("renewed") and _ready(s):
            rows = c["records"][f["index"] :]
            if any(
                r["field"] == "Cierre"
                and r["tm"] >= f["renewed"]
                and any(p["id"] == r["ref"] and p.get("resolved") for p in rows)
                for r in rows
            ):
                f["updated"] = s["last"]["seq"]
                self._mark("Relevo conciliado", by=self.actor)

    def _limited(self, command):
        c = _course(self.s)
        if not c or command.get("uploaded") or command["code"] in RECOVERY:
            return False
        f = c["flags"]
        return "before" in f and (
            "renewed" not in f or (c["spec"]["code"] == "CYB-10" and "verified" not in f)
        )

    def dispatch(self, c):
        if self._limited(c):
            self.phase(c, "RECHAZADO", "Conciliá la supervisión y el relevo antes de intervenir.")
            return
        super().dispatch(c)

    def process(self, data, roles):
        if self.action == "release" and _course(self.s):
            cmd = next((p for p in self.s["commands"] if p["id"] == data.get("id")), None)
            if cmd and cmd["code"] == "PAY_ACQUIRE" and cmd["at"] > self.s["t"]:
                check(
                    not self._limited(cmd),
                    "Carga temporizada inhibida mientras se concilia la supervisión.",
                )
        super().process(data, roles)

    def intervene(self, roles, d):
        s = self.s
        c = _course(s)
        if not c:
            return super().intervene(roles, d)
        f = c["flags"]
        op = d.get("operation")
        code = c["spec"]["code"]
        if not set(roles) & TECH or (op == "repair" and not set(roles) & RESTORE):
            raise Forbidden("Se requiere la función responsable de la comprobación.")
        check(
            not s["closed"] and "before" in f and not f.get("verified"),
            "Comprobación fuera de fase.",
        )
        rows = c["records"][f["index"] :]
        evidence = any(r["field"] == "Evidencia" for r in rows)
        if code == "CYB-09" and op == "inspect":
            f["inspection"] = s["last"]["seq"]
            self.event("INGENIERÍA", "Revisión de calibración del puesto.")
            return
        if code == "CYB-09" and op == "repair":
            check(
                f.get("inspection")
                and not f.get("restored")
                and evidence
                and any(r["field"] == "Decisión" for r in rows),
                "Revisá calibración y registrá evidencia y decisión.",
            )
            f["restored"] = s["last"]["seq"]
            self._mark("Restitución del ajuste local", by=self.actor)
            self.event("INGENIERÍA", "Lectura restituida. Esperá una nueva muestra.")
            return
        check(
            op == "verify" and f.get("renewed") and _ready(s),
            "Se requiere nueva telemetría válida en contacto.",
        )
        if code == "CYB-10":
            check(
                f.get("updated"),
                "Faltan cierre vinculado posterior a la recuperación y relevo actualizado.",
            )
        else:
            check(evidence, "Falta registrar evidencia del contraste.")
        f["verified"] = s["last"]["seq"]
        self._mark("Verificación técnica", by=self.actor)
        self.event(
            "PUESTO", f"Comprobación técnica en TM {f['verified']}. Revisión humana pendiente."
        )

    def presentation(self, result, s, roles):
        c = _course(s)
        if not c:
            return super().presentation(result, s, roles)
        f = c["flags"]
        code = c["spec"]["code"]
        last = s["last"]
        status = {"TM recibida": str(last["seq"]), "Antigüedad": str(s["t"] - last["t"]) + " s"}
        if code == "CYB-09":
            if "before" in f and not f.get("restored") and "instructor" not in roles:
                row = deepcopy(last)
                row["values"]["EPS_SOC"] = round(row["values"]["EPS_SOC"] * 0.85, 5)
                row["quality"]["EPS_SOC"] = "SUSPECT"
                result["last"] = row
            if f.get("inspection"):
                status.update(
                    {
                        "Canal": "EPS_SOC · %",
                        "Ganancia instalada": "1,00" if f.get("restored") else "0,85",
                        "Ganancia de referencia": "1,00",
                        "Fuente": "Misma recepción de misión. Verificar con Wh y capacidad.",
                    }
                )
        if code == "CYB-04":
            status["Calidad TCS_CAM"] = last["quality"].get("TCS_CAM", "GOOD")
        if code == "CYB-10":
            status["Último parte"] = (
                ("TM " + str(s["handover"]["sample"])) if s.get("handover") else "Sin emitir"
            )
        actions = []
        if f.get("verified"):
            status["Comprobación técnica"] = "TM " + str(f["verified"])
        elif not s["closed"] and set(roles) & TECH:
            if code == "CYB-09" and not f.get("restored"):
                actions.append(("inspect", "Revisar calibración"))
                if f.get("inspection") and set(roles) & RESTORE:
                    actions.append(("repair", "Restituir lectura"))
            actions.append(("verify", "Verificar capacidad"))
        result["course"]["range"] = dict(status=status, actions=actions)
