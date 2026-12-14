"""Autoridad del ejercicio. No conoce el archivo de la misión en servicio."""

import json
import re
import secrets
import threading
from copy import deepcopy

from . import nave
from .archivo import BASE, Corrupt, Forbidden, Invalid, Ledger, check, secure, wall
from .diccionario import COMANDOS, FALLAS
from .plan import CODES, PAY, PENDING, ZERO, Geometry, check_plan, integer, projection, validate
from .reglas import AUTH, PROCEDURES, ROLES, report
from .segmento import Worker

FAULTS = {
    **FALLAS,
    **{"GS_" + k: "Indisponibilidad de " + k for k in CODES},
    "GAP": "Interrupción de bajada durante 45 s",
    "DELAY": "Demorar 15 s una muestra de tierra",
    "DUP": "Reentrega de una muestra de tierra",
}
MASTER = {"TÉCNICO", "SEGURIDAD", "MISIÓN"}
FINAL = {"VERIFICADO", "RECHAZADO", "TIEMPO AGOTADO", "CANCELADO", "INTERRUMPIDO"}
DOMAINS = {"D": "TÉCNICO", "E": "SEGURIDAD", "F": "SEGURIDAD"}


def clean(text, minimum=4):
    check(
        isinstance(text, str)
        and minimum <= len(text.strip()) <= 420
        and all(c.isprintable() or c == "\n" for c in text),
        f"Escribí entre {minimum} y 420 caracteres.",
    )
    return text.strip()


def find(rows, key):
    for item in rows:
        if item["id"] == key:
            return item
    raise Invalid("Referencia desconocida.")


def initial(mode, goal):
    return dict(
        run=secrets.token_hex(6),
        mode=mode,
        goal=goal,
        t=0,
        speed=0,
        station=None,
        selection="AUTO",
        seq=0,
        stations={
            k: dict(maintenance=False, failed=False, received=0, lost=0, last=None) for k in CODES
        },
        ship=nave.inicial(),
        last=None,
        lit_watts=0,
        products=[],
        alarms={},
        down_until=0,
        deferred=[],
        transport=None,
        commands=[],
        incidents=[],
        procedures={},
        tasks=[],
        closed=False,
        grade=None,
        evidence=[],
        previous=None,
    )


def ground_result(validation=False):
    """Una corrida de aceptación jamás acredita una intervención de un alumno."""
    folder = BASE / "tierra"
    name = "validacion.json" if validation else "aula.json"
    try:
        path = secure(folder / name)
        if not path.is_file():  # Primeras corridas con un índice sin separación.
            path = secure(folder / "resultado.json")
        if not path.is_file() or path.stat().st_size > 65536:
            return None
        raw = path.read_bytes()
        data = json.loads(raw)
        if (
            not isinstance(data, dict)
            or data.get("schema") != "socl.ground.v1"
            or data.get("validation") is not validation
            or not isinstance(data.get("measured_at"), str)
            or not isinstance(data.get("run_id"), str)
            or not re.fullmatch("[0-9a-f]{32}", data["run_id"])
            or not isinstance(data.get("cases"), dict)
            or not data["cases"].keys() <= DOMAINS.keys()
        ):
            return None
        for case in data["cases"].values():
            if (
                not isinstance(case, dict)
                or type(case.get("ok")) is not bool
                or not isinstance(case.get("expected"), str)
                or not isinstance(case.get("observed"), dict)
            ):
                return None
        archive = secure(folder / data["run_id"] / "resultado.json")
        if archive.stat().st_size != len(raw) or archive.read_bytes() != raw:
            return None
        return {k: data[k] for k in ("validation", "run_id", "measured_at", "cases")}
    except (ValueError, OSError, Corrupt, RecursionError):
        return None


class Control:
    faults = FAULTS
    delivery_events = ("DELAY", "DUP")

    def __init__(self, folder, *, validation=False, reserved_run=None, workers=None):
        if reserved_run is not None:
            check(
                isinstance(reserved_run, str) and re.fullmatch("[a-f0-9]{12}", reserved_run),
                "Identificador de reserva no válido.",
            )
        if workers is not None:
            check(
                reserved_run is not None
                and tuple(w.role for w in workers) == ("nave", "enlace")
                and all(w.child and w.child.is_alive() and w.step == 0 for w in workers),
                "La reserva requiere procesos nuevos sin tramas previas.",
            )
        self.validation = validation
        self.lock = threading.RLock()
        self.store = Ledger(folder)
        self.geo = Geometry()
        self.vehicle, self.link = workers or (Worker("nave"), Worker("enlace"))
        try:
            if reserved_run is not None:
                check(self.store.state is None, "La reserva requiere un libro nuevo.")
            if self.store.state is None:
                self.vehicle.start()
                self.link.start()
                self.s = initial(
                    "operativo",
                    "Obtener una escena, conservar energía y verificar la entrega durante un contacto.",
                )
                if reserved_run is not None:
                    self.s["run"] = reserved_run
                self.begin("sistema", "inicio")
                self.sample(0)
                self.event("TURNO", "Inicio de la simulación.")
                self.commit()
            elif self.store.state["speed"]:
                self.s = deepcopy(self.store.state)
                self.begin("sistema", "reinicio")
                self.s["speed"] = 0
                self.event("PAUSA", "Reinicio en pausa. Contrastar la última muestra.")
                self.commit()
        except BaseException:
            self.close()
            raise

    def begin(self, actor, action):
        self.actor, self.action, self.events, self.rows = actor, action, [], []

    def event(self, kind, detail, severity="info", ref=None, private=False):
        self.events.append(
            dict(
                id=f"E{self.store.revision + 1}.{len(self.events) + 1}",
                t=self.s["t"],
                wall=wall(),
                actor=self.actor,
                kind=kind,
                detail=detail,
                severity=severity,
                ref=ref,
                private=private,
            )
        )

    def commit(self):
        self.store.commit(self.s, self.actor, self.action, self.events, self.rows)

    def close(self):
        self.vehicle.close()
        self.link.close()
        self.geo.close()
        self.store.close()

    def environment(self):
        return self.geo.at(self.s["t"], self.s)

    def call(self, env, op, payload):
        args = {k: v for k, v in env.items() if k != "sites"}
        state, events, tx, values, quality = self.vehicle.call(self.s["ship"], args, op, payload)
        self.s["ship"] = state
        return events, tx, values, quality

    def phase(self, c, status, reason=""):
        c["status"] = status
        c["history"].append(
            dict(t=self.s["t"], wall=wall(), status=status, reason=reason, by=self.actor)
        )
        self.event(
            "TC",
            c["code"] + " · " + status + (" · " + reason if reason else ""),
            "warn" if status in FINAL - {"VERIFICADO", "CANCELADO"} else "info",
            c["id"],
        )

    def supervised(self, c):
        """Exigir referencia recibida al transmitir, sin adelantar la decisión al plan."""
        last = self.s["last"]
        if self.s["t"] - last["t"] > 15 and c["code"] not in ("SYS_QUERY", "COMMS_SELECT"):
            return False
        fields = ["OBC_TC_COUNT", "OBC_TC_TAG"]
        if c["code"] == "PAY_DELETE":
            fields.append("OBC_FREE")
        if c["code"] == "SYS_QUERY":
            fields.append("OBC_QUERIES")
        return all(k in last["values"] and k not in last["quality"] for k in fields)

    def dispatch(self, c):
        s = self.s
        env = self.environment()
        if any(q is not c and q["status"] in ("EJECUTADO", "SIN ACUSE") for q in s["commands"]):
            self.phase(c, "RECHAZADO", "Otra orden aún necesita verificación.")
            return
        uploaded = c.get("uploaded", False)
        if not uploaded:
            if not self.supervised(c):
                self.phase(c, "RECHAZADO", "Telemetría de referencia vencida o sin calidad.")
                return
            if c["station"] != "AUTO" and s["selection"] == "AUTO":
                env = self.geo.at(s["t"], dict(s, selection=c["station"]))
            if not env["link"] or c["station"] not in ("AUTO", env["station"]):
                self.phase(c, "RECHAZADO", "No hay contacto por la estación asignada.")
                return
            self.phase(c, "TRANSMITIDO", env["station"])
            if not nave.subida(s["ship"], env):
                self.phase(c, "SIN ACUSE", "Sin confirmación de recepción.")
                return
            self.phase(c, "RECIBIDO")
        try:
            events, _, _, _ = self.call(env, "stored" if uploaded else "tc", [c["code"], c["args"]])
        except Invalid as exc:
            self.phase(c, "RECHAZADO", str(exc))
            return
        self.phase(c, "ACEPTADO")
        c["sample_before"] = s["last"]["seq"]
        c["count_before"] = s["last"]["values"]["OBC_TC_COUNT"]
        c["before"] = {k: s["last"]["values"][k] for k in ("OBC_QUERIES", "OBC_FREE")}
        self.phase(c, "EJECUTADO", "Pendiente de telemetría posterior.")
        for e in events:
            self.event(e["kind"], e["detail"], e["severity"], c["id"])

    def receive(self, row, env):
        """El puesto autónomo no necesita un receptor Linux."""
        return row

    def sample(self, dt):
        s = self.s
        t = s["t"]
        env = self.environment()
        for job in s["tasks"]:
            if not job["done"] and job["at"] <= t:
                code = job["fault"]
                if code.startswith("GS_"):
                    s["stations"][code[3:]]["failed"] = True
                    env = self.environment()
                    self.event("ESTACIÓN", code[3:] + " · Sin servicio.", "warn")
                elif code == "GAP":
                    s["down_until"] = t + 45
                elif code in self.delivery_events:
                    s["transport"] = code
                else:
                    try:
                        self.call(env, "fault", code)
                    except Invalid as exc:
                        job.update(done=True, error=str(exc))
                        self.event(
                            "INSTRUCTOR",
                            "No se pudo aplicar " + code + ": " + str(exc),
                            "warn",
                            private=True,
                        )
                        continue
                job["done"] = True
                self.event("INSTRUCTOR", code, "info", private=True)
        station = env["station"]
        if station != s["station"]:
            previous = s["station"]
            self.event("CONTACTO", f"{previous or '—'} → {station or '—'}")
            s["station"] = station
        events, tx, values, quality = self.call(env, "tick" if dt else "read", dt)
        row = None
        s["seq"] += 1
        if station and tx and t >= s["down_until"]:
            row = self.link.call(
                {k: env[k] for k in ("station", "el", "link")},
                values,
                quality,
                s["seq"],
                ZERO + t * 1000,
            )
        # Archivar el orden de llegada sin promover una repetición ni una
        # entrega tardía a evidencia de una orden o nueva instantánea de nave.
        for delayed in list(s["deferred"]):
            if delayed["received"] <= ZERO + t * 1000 + 250:
                s["deferred"].remove(delayed)
                delivered = self.receive(dict(delayed, wall=wall()), env)
                if delivered:
                    self.rows.append(delivered)
                    self.event(
                        "CALIDAD", f"Recepción diferida · TM {delayed['seq']} · 15 s.", "warn"
                    )
        if row and s["transport"] == "DELAY":
            s["transport"] = None
            s["deferred"].append(dict(row, received=row["received"] + 15000))
            row = None
        if row:
            row = self.receive(dict(row, wall=wall()), env)
        if row and (
            row["seq"] != s["seq"]
            or row["utc"] != ZERO + t * 1000
            or not 0 <= row["received"] - row["utc"] <= 5000
        ):
            self.rows.append(row)
            self.event(
                "CALIDAD", "Recepción fuera de secuencia o tardía. Se retiene la última TM.", "warn"
            )
            row = None
        if row:
            self.rows.append(row)
            if s["transport"] == "DUP":
                s["transport"] = None
                again = self.receive(dict(row, received=row["received"] + 1), env)
                if again:
                    self.rows.append(again)
                    self.event(
                        "CALIDAD", f"Reentrega · TM {row['seq']} · no actualiza el estado.", "warn"
                    )
            s["last"] = dict(row, t=t, station=station)
            s["products"] = deepcopy(s["ship"]["products"])
            if row["values"]["EPS_SUNLIT"] and not {"EPS_SUNLIT", "EPS_SOLAR"}.intersection(
                row["quality"]
            ):
                s["lit_watts"] = row["values"]["EPS_SOLAR"]
            active = s["stations"][station]
            active["received"] += 1
            active["last"] = t
            if s["previous"] == "unexpected":
                self.event("TM", "Recepción recuperada por " + station)
            for e in events:
                self.event(e["kind"], e["detail"], e["severity"])
            for alarm, a in s["ship"]["alarms"].items():
                if a != s["alarms"].get(alarm):
                    self.event(
                        "FDIR",
                        a["detail"] + (" · activa" if a["active"] else " · inactiva"),
                        a["severity"] if a["active"] else "info",
                        alarm,
                    )
            s["alarms"] = deepcopy(s["ship"]["alarms"])
            s["previous"] = "contact"
        elif station:
            s["stations"][station]["lost"] += 1
            if s["previous"] != "unexpected":
                self.event("TM", "Sin nueva muestra con estación visible.", "warn")
            s["previous"] = "unexpected"
        else:
            s["previous"] = "unassigned" if any(p["visible"] for p in env["sites"]) else "los"
        for c in s["commands"]:
            state = c["status"]
            if state in FINAL:
                continue
            if state == "EN COLA" and c["at"] == t:
                self.dispatch(c)
            elif state in ("EJECUTADO", "SIN ACUSE"):
                if (
                    row
                    and state == "EJECUTADO"
                    and c["at"] < t <= c["deadline"]
                    and row["seq"] > c["sample_before"]
                    and row["values"]["OBC_TC_COUNT"] > c["count_before"]
                    and nave.verificar(
                        row["values"], c["code"], c["args"], row["quality"], c.get("before")
                    )
                ):
                    c["sample_after"] = row["seq"]
                    self.phase(c, "VERIFICADO", "TM " + str(row["seq"]))
                elif t >= c["deadline"]:
                    self.phase(c, "TIEMPO AGOTADO", "Conciliar la telemetría antes de reintentar.")
            elif t > c["at"]:
                self.phase(c, "TIEMPO AGOTADO", "Se perdió la ventana de liberación.")

    def advance(self, delta):
        check(integer(delta, 5, 43200) and delta % 5 == 0, "Usá pasos de 5 s hasta 12 h.")
        for _ in range(delta // 5):
            self.s["t"] += 5
            self.sample(5)

    def submit(self, data):
        s = self.s
        items = data.get("items")
        check(
            isinstance(items, list) and 1 <= len(items) <= 12,
            "Se permiten entre 1 y 12 actividades por secuencia.",
        )
        drafts = []
        for item in items:
            check(
                type(item) is dict and set(item) <= {"at", "code", "args", "station"},
                "Formato de orden inválido.",
            )
            code, args = item.get("code"), item.get("args")
            validate(code, args)
            if self.action == "plan":
                check(code in PAY, "Planificación sólo reserva adquisiciones y descargas.")
            at = item.get("at", s["t"])
            check(integer(at, s["t"], s["t"] + 43200), "Hora de actividad inválida.")
            d = COMANDOS[code]
            cid = f"C{len(s['commands']) + len(drafts) + 1:04}"
            drafts.append(
                dict(
                    id=cid,
                    group=self.store.revision + 1,
                    code=code,
                    args=args,
                    station=item.get("station", "AUTO"),
                    at=at,
                    end=at + PAY.get(code, 5),
                    critical=d["critical"],
                    deadline=at + d["timeout"],
                    requested=self.actor,
                    approved=None,
                    released=None,
                    status="SOLICITADO",
                    history=[],
                )
            )
        check_plan(self.geo, s, drafts)
        for c in drafts:
            s["commands"].append(c)
            self.phase(c, "SOLICITADO")
            if not c["critical"]:
                self.phase(c, "APROBADO", "Regla de vuelo sin segunda firma.")

    def process(self, data, roles):
        s = self.s
        c = find(s["commands"], data.get("id"))
        check(c["status"] in PENDING, "La orden ya está en ejecución o finalizó.")
        if self.action == "approve":
            check(c["status"] == "SOLICITADO" and c["critical"], "La orden no requiere aprobación.")
            if self.actor == c["requested"]:
                raise Forbidden("Se exige otra identidad de dirección.")
            c["approved"] = self.actor
            self.phase(c, "APROBADO", clean(data.get("reason")))
        elif self.action == "cancel":
            if not set(roles) & {"controller", "director"} and self.actor != c["requested"]:
                raise Forbidden("No podés cancelar este plan.")
            if c.get("uploaded"):
                check(
                    self.environment()["link"] and nave.subida(s["ship"], self.environment()),
                    "Falta enlace para cancelar la secuencia embarcada.",
                )
            self.phase(c, "CANCELADO", clean(data.get("reason")))
        else:
            check(c["status"] == "APROBADO", "Falta aprobación o ya fue liberada.")
            if c["critical"] and (not c["approved"] or c["approved"] == self.actor):
                raise Forbidden("La dirección que aprueba no puede liberar esta orden.")
            check_plan(self.geo, s, [c])
            c["released"] = self.actor
            self.phase(c, "EN COLA")
            if c["at"] == s["t"]:
                self.dispatch(c)
            elif c["code"] == "PAY_ACQUIRE":
                env = self.environment()
                check(self.supervised(c), "Telemetría de referencia vencida o sin calidad.")
                check(
                    env["link"] and nave.subida(s["ship"], env),
                    "Se requiere enlace para cargar la actividad.",
                )
                self.phase(c, "TRANSMITIDO", env["station"])
                self.phase(c, "RECIBIDO", "Secuencia temporizada a bordo.")
                c["uploaded"] = True
                self.phase(c, "EN COLA", "Esperando la hora de adquisición.")

    def exercise(self, data):
        s = self.s
        check(s["closed"], "Cerrá y evaluá el ejercicio previo.")
        check(s["grade"] is not None, "Completá la revisión de desempeño.")
        check(data.get("mode") in ("guiado", "operativo"), "Modalidad inválida.")
        self.s = initial(data["mode"], clean(data.get("goal"), 10))
        self.sample(0)
        self.event("TURNO", "Nueva práctica en pausa.")

    def evidence(self, data):
        s = self.s
        row = s["last"]
        return dict(
            wall=wall(),
            t=s["t"],
            actor=self.actor,
            text=clean(data.get("text")),
            tm=row["seq"],
            age=s["t"] - row["t"],
        )

    def procedure(self, data, roles):
        key = data.get("key")
        check(isinstance(key, str) and key in PROCEDURES, "Procedimiento desconocido.")
        p = PROCEDURES[key]
        rec = self.s["procedures"].setdefault(
            key, dict(version=p["version"], steps=[], status="ABIERTO")
        )
        state = data.get("status")
        check(
            rec["status"] == "ABIERTO" and state in ("PASO", "INTERRUMPIDO", "CERRADO"),
            "Estado de procedimiento inválido.",
        )
        if state == "PASO":
            check(len(rec["steps"]) < len(p["steps"]), "No quedan pasos.")
            rec["steps"].append(self.evidence(data))
        else:
            if state == "CERRADO":
                check(len(rec["steps"]) == len(p["steps"]), "Faltan verificaciones.")
                if p["channels"]:
                    check(
                        self.s["last"]["seq"] > rec["steps"][0]["tm"]
                        and self.s["t"] - self.s["last"]["t"] <= 15,
                        "Requiere evidencia posterior y reciente.",
                    )
            rec.update(status=state, closure=self.evidence(data))
        self.event("PROCEDIMIENTO", key + " · " + state, ref=key)

    def incident(self, data):
        s = self.s
        items = s["incidents"]
        evidence = self.evidence(data)
        if self.action == "incident":
            domain = data.get("domain")
            check(isinstance(domain, str) and domain in MASTER, "Dominio inválido.")
            case = dict(
                id=f"I{len(items) + 1:03}",
                domain=domain,
                owner=self.actor,
                steps=[],
                status="ABIERTO",
            )
            items.append(case)
        else:
            case = find(items, data.get("id"))
            status = data.get("status")
            choices = {
                "ABIERTO": "DIAGNÓSTICO",
                "DIAGNÓSTICO": "INTERVENCIÓN",
                "INTERVENCIÓN": "VERIFICACIÓN",
                "VERIFICACIÓN": "CERRADO",
            }
            check(
                case["status"] in choices and choices[case["status"]] == status,
                "Completá el diagnóstico, intervención y verificación en orden.",
            )
            if status == "VERIFICACIÓN" and case["domain"] == "MISIÓN":
                check(
                    evidence["age"] <= 15 and evidence["tm"] > case["steps"][-1]["tm"],
                    "Esperá una nueva trama de verificación.",
                )
            case["status"] = status
        ref = data.get("ref")
        if ref:
            refs = (
                {c["id"] for c in s["commands"]}
                | set(s["alarms"])
                | set(s["procedures"])
                | {i["id"] for i in s["evidence"]}
                | {e["id"] for e in self.store.notes if not e["private"]}
            )
            check(isinstance(ref, str) and ref in refs, "Referencia no verificable.")
        case["steps"].append(dict(evidence, stage=case["status"], ref=ref))
        self.event(
            case["domain"],
            case["id"] + " · " + case["status"] + " · " + evidence["text"],
            ref=case["id"],
        )

    def _allows(self, state, roles, action):
        return action in AUTH and bool(AUTH[action].intersection(roles))

    def apply(self, roles, d):
        s = self.s
        action = self.action
        if not self._allows(s, roles, action):
            raise Forbidden("Función no autorizada para esta acción.")
        check(not s["closed"] or action in ("exercise", "grade", "handover"), "Ejercicio cerrado.")
        if action == "step":
            self.advance(d.get("seconds"))
        elif action == "speed":
            n = d.get("speed")
            check(type(n) is int and n in (0, 1, 5, 30), "Escala no disponible.")
            s["speed"] = n
            self.event("RELOJ", f"Velocidad ×{n}")
        elif action in ("order", "plan"):
            self.submit(d)
        elif action in ("release", "approve", "cancel"):
            self.process(d, roles)
        elif action == "station":
            name = d.get("name")
            check(name in ("AUTO", *CODES), "Estación desconocida.")
            what = d.get("operation")
            if what == "select":
                if name != "AUTO":
                    site = s["stations"][name]
                    check(not (site["maintenance"] or site["failed"]), "Estación indisponible.")
                s["selection"] = name
            else:
                check(
                    name != "AUTO" and what in ("maintenance", "enable", "recover"),
                    "Intervención inválida.",
                )
                site = s["stations"][name]
                if what == "recover":
                    check(
                        site["failed"] and site["maintenance"],
                        "Primero retirar de servicio una estación fallida.",
                    )
                    site["failed"] = False
                else:
                    site["maintenance"] = what == "maintenance"
            self.event("ESTACIÓN", f"{name} · {what} · " + clean(d.get("reason")))
        elif action == "exercise":
            self.exercise(d)
        elif action == "inject":
            at = d.get("at")
            code = d.get("fault")
            check(
                isinstance(code, str)
                and code in self.faults
                and integer(at, s["t"] + 5, s["t"] + 43200)
                and at % 5 == 0,
                "Evento o tiempo inválido.",
            )
            s["tasks"].append(dict(at=at, fault=code, done=False))
            self.event("INSTRUCTOR", "Programado " + code, private=True)
        elif action == "finish":
            s.update(closed=True, speed=0)
            self.event("CIERRE", clean(d.get("reason")))
        elif action == "grade":
            check(s["closed"] and s["grade"] is None, "Evaluación fuera de fase.")
            fields = ("diagnosis", "decision", "verification")
            check(all(integer(d.get(k), 0, 4) for k in fields), "Calificá cada dimensión de 0 a 4.")
            s["grade"] = {k: d[k] for k in fields} | self.evidence(d)
            self.event("REVISIÓN", "Evaluación y devolución disponibles.")
        elif action == "procedure":
            self.procedure(d, roles)
        elif action in ("incident", "follow"):
            self.incident(d)
        elif action == "note":
            self.event("BITÁCORA", clean(d.get("text")))
        elif action == "handover":
            memo = report(s, self.actor, [e for e in self.store.notes if not e["private"]])
            memo["next"] = clean(d.get("text"))
            memo["wall"] = wall()
            s["handover"] = deepcopy(memo)
            self.event("RELEVO", memo["next"])
        elif action == "import":
            data = ground_result(self.validation)
            letter = d.get("case")
            check(
                data
                and d.get("run") == data["run_id"]
                and letter in ("D", "E", "F")
                and isinstance(data.get("cases", {}).get(letter), dict),
                "Verificá la ejecución y actualizá la evidencia del caso.",
            )
            identifier = letter + "-" + data["run_id"]
            check(
                not any(e["id"] == identifier for e in s["evidence"]), "Evidencia ya incorporada."
            )
            s["evidence"].append(
                dict(
                    id=identifier,
                    domain=DOMAINS[letter],
                    case=data["cases"][letter],
                    measured_at=data["measured_at"],
                    validation=data["validation"],
                )
            )
            self.event("AULA", "Evidencia de ejercicio terrestre " + letter, ref=identifier)

    def execute(self, actor, roles, revision, data):
        with self.lock:
            self.store.verify()
            check(
                type(revision) is int and revision == self.store.revision,
                "Vista desactualizada. Volvé a consultar.",
            )
            check(
                isinstance(data, dict) and isinstance(data.get("action"), str),
                "Solicitud inválida.",
            )
            action = data["action"]
            self.s = deepcopy(self.store.state)
            self.begin(actor, action if action in AUTH else "desconocida")
            try:
                self.apply(roles, data)
            except Invalid as exc:
                self.s = self.store.state
                self.begin(actor, "rechazo")
                self.event(
                    "RECHAZO",
                    str(exc),
                    "warn",
                    private=action in ("inject", "grade", "finish", "exercise"),
                )
                self.commit()
                raise
            self.commit()
            return self.store.revision

    def clock(self, seconds):
        with self.lock:
            if not self.store.state["speed"]:
                return
            self.execute(
                "reloj", ["controller"], self.store.revision, dict(action="step", seconds=seconds)
            )

    def engineering(self):
        with self.lock:
            self.store.verify()
            return dict(
                rows=list(self.store.samples),
                now=ZERO + self.store.state["t"] * 1000 + 250,
                run=self.store.run,
                total=self.store.total,
            )

    def view(self, roles):
        with self.lock:
            self.store.verify()
            s = self.store.state
            instructor = "instructor" in roles
            keys = (
                "run",
                "mode",
                "goal",
                "t",
                "speed",
                "last",
                "products",
                "alarms",
                "commands",
                "incidents",
                "procedures",
                "selection",
                "closed",
                "grade",
                "handover",
                "evidence",
                "previous",
            )
            body = {k: s.get(k) for k in keys}
            if instructor or s["closed"]:
                body.update(tasks=s["tasks"], faults=self.faults)
            passes, shadow = self.geo.calendar(s["t"])
            return dict(
                body,
                revision=self.store.revision,
                epoch=ZERO,
                wall=wall(),
                now=self.geo.at(s["t"], s),
                contacts=passes,
                eclipses=shadow,
                projection=projection(s, shadow, s["commands"], passes, geo=self.geo),
                track=self.geo.track(s["t"] // 60 * 60),
                events=[e for e in self.store.notes if instructor or not e["private"]][-160:],
                permissions=[k for k in AUTH if self._allows(s, roles, k)],
                roles=[ROLES[r] for r in roles],
                total=self.store.total,
            )

    def download(self, key):
        with self.lock:
            self.store.verify()
            product = find(self.store.state["products"], key)
            check(product["status"] == "DELIVERED", "Entrega no verificada.")
            import hashlib

            image = nave.imagen(product)
            check(hashlib.sha256(image).hexdigest() == product["digest"], "Huella inconsistente.")
            return image
