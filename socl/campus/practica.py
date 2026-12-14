"""El mismo Control y el mismo protocolo de órdenes en entrenamiento y operación."""

from copy import deepcopy

from socl.avanzado.archivo import Forbidden, check, wall
from socl.avanzado.control import FINAL, Control, clean, find
from socl.avanzado.reglas import ROLES, WRITE, report
from socl.centro.turno import Turno

from .continuidad import Continuity
from .programas import MODES, PROGRAMS, RUBRIC
from .rango import Range

FIELDS = (
    "Estado inicial",
    "Alerta",
    "Hipótesis",
    "Evidencia",
    "Activo",
    "Impacto",
    "Decisión",
    "Acción autorizada",
    "Recuperación",
    "Riesgo residual",
    "Pendiente",
    "Escalamiento",
    "Incidente",
    "Mensaje",
    "Solicitud",
    "Acuse",
    "Restricción temporal",
    "Cierre",
)


PENDING = ("Pendiente", "Escalamiento", "Incidente", "Solicitud")


def require(condition):
    if not condition:
        raise Forbidden("La función asignada no permite esta acción.")


class Training:
    def prepare(self, spec):
        with self.lock:
            live = self.store.state
            if "course" in live:
                check(live["course"]["spec"] == spec, "El libro pertenece a otra práctica.")
                return
            check(self.store.revision == 1 and live["t"] == 0, "Se requiere un libro nuevo.")
            self.s = deepcopy(live)
            self.begin("docencia", "preparar")
            p = PROGRAMS[spec["code"]]
            offset = spec["delay"] + spec["variant"] * 5
            self.s.update(
                mode="guiado" if spec["mode"] == "Guiada" else "operativo", goal=p.objective
            )
            self.s["course"] = dict(
                spec=spec,
                wall=wall(),
                records=[],
                review=None,
                flags={},
                markers=[],
                armed=False,
                reference=self.s["last"]["values"]["TCS_BAT_A"],
                offset=offset,
            )
            for code, t in p.events:
                self.s["tasks"].append(dict(fault=code, at=t + offset, done=False))
            self.event("INSTRUCTOR", spec["code"], private=True)
            self.commit()

    def _record(self, d, roles):
        require(set(roles) & WRITE)
        s = self.s
        rows = s["course"]["records"]
        field = d.get("field")
        check(field in FIELDS and len(rows) < 300, "Tipo de anotación inválido o expediente lleno.")
        owner = d.get("owner")
        check(
            isinstance(owner, str) and owner in ROLES and owner != "observer",
            "Responsable no disponible.",
        )
        sender = d.get("seat")
        if sender:
            require(isinstance(sender, str) and sender in roles and sender in WRITE)
        elif len(set(roles) & WRITE) == 1:
            sender = next(iter(set(roles) & WRITE))
        proof = d.get("proof")
        if proof:
            case = s["course"]["flags"].get("forensics", {})
            check(
                isinstance(proof, str) and any(op["id"] == proof for op in case.get("actions", [])),
                "Recibo de otra práctica o inexistente.",
            )
        ref = d.get("ref")
        text = clean(d.get("text"), 8)
        tm = s["last"]
        if ref:
            check(isinstance(ref, str), "Referencia inválida.")
            origin = find(rows, ref)
            check(
                origin["field"] in PENDING and not origin.get("resolved"),
                "No está pendiente.",
            )
            if field == "Acuse":
                require(origin["owner"] in roles and sender == origin["owner"])
                check(
                    origin["by"] != self.actor,
                    "El acuse requiere otra identidad. Usá Mensaje para un cambio de puesto individual.",
                )
                check(not origin.get("ack"), "Ya se confirmó la recepción.")
                origin["ack"] = f"R{len(rows) + 1:03}"
                owner = sender
            if field == "Cierre":
                require(origin["owner"] in roles or "director" in roles)
                origin["resolved"] = True
        else:
            check(field not in ("Cierre", "Acuse"), "Vinculá el pendiente que se resuelve.")
        entry = dict(
            id=f"R{len(rows) + 1:03}",
            time=wall(),
            t=s["t"],
            tm=tm["seq"],
            age=s["t"] - tm["t"],
            field=field,
            owner=owner,
            text=text,
            by=self.actor,
            seat=sender,
            proof=proof,
            ref=ref,
            run=s["run"],
        )
        rows.append(entry)
        self.event("EXPEDIENTE", field + " · " + ROLES[owner] + " · " + text, ref=entry["id"])

    def execute(self, actor, roles, revision, data):
        with self.lock:
            state = self.store.state
            # La única operación tolerante a un tick concurrente es la pausa docente.
            if (
                "instructor" in roles
                and isinstance(data, dict)
                and data.get("action") == "speed"
                and type(data.get("speed")) is int
                and data["speed"] == 0
                and data.get("run") == state["run"]
                and type(revision) is int
                and 1 <= revision <= self.store.revision
                and state.get("course", {}).get("spec", {}).get("mode") in MODES[2:]
            ):
                revision = self.store.revision
            return super().execute(actor, roles, revision, data)

    def _allows(self, state, roles, action):
        course = state.get("course")
        if action in ("step", "speed") and course and course["spec"]["mode"] in MODES[:2]:
            return any(role in ROLES for role in roles)
        return super()._allows(state, roles, action)

    def apply(self, roles, d):
        s = self.s
        c = s.get("course")
        if not c:
            return super().apply(roles, d)
        if d.get("action") in ("rubric", "record", "range", "start_clock", "deliver"):
            self.action = d["action"]
        action = self.action
        instructor = "instructor" in roles
        strict = c["spec"]["mode"] in MODES[2:]
        if action in ("exercise", "import"):
            raise Forbidden("Prepará un libro separado desde el lanzador.")
        if action == "grade":
            raise Forbidden("Usá Evaluación en el Hub para registrar la revisión del turno.")
        if s["closed"] and action == "handover":
            raise Forbidden("El informe de cierre es definitivo.")
        if strict and action in ("step", "speed") and self.actor != "reloj":
            require(instructor and action == "speed" and d.get("speed") in (0, 1))
        if action == "rubric":
            require(instructor)
            check(
                s["closed"] and c["review"] is None,
                "La revisión requiere cierre previo y una sola entrega.",
            )
            marks = d.get("marks")
            check(
                type(marks) is list
                and len(marks) == len(RUBRIC)
                and all(type(i) is int and 0 <= i <= 4 for i in marks),
                "Falta puntuar alguna dimensión.",
            )
            c["review"] = dict(
                marks=marks, feedback=clean(d.get("text"), 16), by=self.actor, time=wall()
            )
            self.event("DEVOLUCIÓN", "Revisión registrada.")
            return
        if action == "record":
            check(not s["closed"], "Expediente cerrado.")
            return self._record(d, roles)
        if action == "start_clock":
            require(instructor and strict)
            check(not s["closed"], "El ejercicio terminó.")
            s["speed"] = 1
            self.event("RELOJ", "Inicio supervisado.")
            return
        if action in ("deliver", "finish"):
            require(instructor if action == "finish" else (set(roles) & WRITE and not strict))
            check(not s["closed"], "Práctica ya cerrada.")
            if action == "finish":
                decision = clean(d.get("reason"))
                note = (s.get("handover") or {}).get("next", decision)
            else:
                decision = "Entrega individual. Revisión humana pendiente."
                note = clean(d.get("text"), 12)
            for cmd in s["commands"]:
                if cmd["status"] not in FINAL:
                    self.phase(cmd, "INTERRUMPIDO", "Entrega sin confirmación final.")
            self.event("CIERRE", decision)
            memo = report(
                s, self.actor, [e for e in [*self.store.notes, *self.events] if not e["private"]]
            )
            memo.update(next=note, closure=decision, wall=wall(), records=c["records"])
            s.update(handover=deepcopy(memo), speed=0, closed=True)
            return
        if action == "range":
            return self.intervene(roles, d)
        if action == "speed" and strict and d.get("speed") == 0:
            self.event("SEGURIDAD", "Pausa supervisada.")
        super().apply(roles, d)
        if action == "handover":
            s["handover"]["records"] = deepcopy(c["records"])

    def intervene(self, roles, d):
        raise Forbidden("La práctica no dispone de intervención técnica.")

    def reference(self):
        from socl.avanzado import nave

        s = self.store.state
        return nave.telemetria(deepcopy(s["ship"]), self.geo.at(s["t"], s))

    def presentation(self, result, s, roles):
        return

    def view(self, roles):
        with self.lock:
            result = super().view(roles)
            s = self.store.state
            c = s.get("course")
            if not c:
                return result
            spec = c["spec"]
            p = PROGRAMS[spec["code"]]
            teacher = "instructor" in roles
            show = teacher or s["closed"]
            strict = spec["mode"] in MODES[2:]
            excluded = {"exercise", "import", "grade"}
            if s["closed"]:
                excluded.update(result["permissions"])
                result["handover"] = deepcopy(s["handover"])
                if result["handover"]:
                    result["handover"]["review"] = deepcopy(c["review"])
                    result["handover"]["rubric"] = RUBRIC
            if strict:
                excluded.add("step")
                if not teacher:
                    excluded.add("speed")
            result["permissions"] = [k for k in result["permissions"] if k not in excluded]
            tools = list(p.tools)
            opened = dict(
                introductory=spec["code"] == "NOM" and spec["mode"] == "Guiada",
                mode=spec["mode"],
                profile=spec["profile"],
                started=c["wall"],
                supervised=strict,
                name=p.name if show or s["mode"] == "guiado" else "Guardia · " + s["run"].upper(),
                objective=p.objective,
                evidence=p.evidence,
                participant=p.participant,
                allowed=p.allowed,
                impact=p.impact,
                tools=tools,
                requires=p.requires,
                records=deepcopy(c["records"]),
                roles=ROLES,
                assigned=list(roles),
                assets=p.assets,
                fields=FIELDS,
                canWrite=bool(set(roles) & WRITE),
                instructor=teacher,
                canDeliver=bool(set(roles) & WRITE and not strict),
                canOrder="controller" in roles,
                rubric=RUBRIC,
                review=c["review"],
                source="Recepción validada" if "centro" in result else "Enlace simulado local",
            )
            if show:
                opened.update(
                    code=spec["code"],
                    recovery=p.recovery,
                    variant=spec["variant"],
                    schedule=[
                        dict(fault=x["fault"], at=x["at"], done=x["done"]) for x in s["tasks"]
                    ],
                    markers=deepcopy(c["markers"]),
                )
            if s["closed"]:
                opened["outcome"] = dict(
                    mode=s["last"]["values"]["OBC_MODE"],
                    delivered=sum(x["status"] == "DELIVERED" for x in s["products"]),
                    verified=sum(x["status"] == "VERIFICADO" for x in s["commands"]),
                    pending=[
                        x["id"]
                        for x in c["records"]
                        if x["field"] in PENDING and not x.get("resolved")
                    ],
                    age=s["t"] - s["last"]["t"],
                )
            result["course"] = opened
            self.presentation(result, s, roles)
            return result


class Basic(Continuity, Training, Control):
    """Essential utiliza los procesos de vuelo y enlace del laboratorio, sin privilegios externos."""


class Integrated(Continuity, Range, Training, Turno):
    """El centro de práctica tiene su propio libro y servidor de ingeniería."""

    def _context(self):
        return dict(super()._context(), campus=True)
