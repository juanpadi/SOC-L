"""Un mismo libro de misión para Meridiano, ingeniería y la cola nativa."""

from copy import deepcopy

from integraciones.ingenieria.perfil import KEYS, decode_tm, encode_tm
from socl.avanzado.archivo import Forbidden, Invalid, check
from socl.avanzado.control import FINAL, Control
from socl.avanzado.plan import ZERO, integer, projection

PROGRAMS = {
    "libre": ("Plan libre", "Prepará el turno con objetivo propio.", ()),
    "escuela": (
        "Escuela · pase inicial",
        "Investigar una anomalía durante el primer contacto y recuperar capacidad.",
        (("HEATER_STUCK", 25),),
    ),
    "campana": (
        "Campaña de observación",
        "Adquirir una escena y demostrar su entrega íntegra en un contacto alternativo.",
        (("GS_COR", 45),),
    ),
    "guardia": (
        "Guardia multisistema",
        "Sostener la misión, revisar calidad y potencia y consignar restricciones.",
        (("DUP", 15), ("DELAY", 30), ("PANEL_DEGRADED", 60)),
    ),
    "analisis": (
        "Integridad del pase",
        "Distinguir discontinuidad, demora y validez de instrumentos.",
        (("DUP", 15), ("DELAY", 25), ("GAP", 60), ("SENSOR_BIAS", 115)),
    ),
}


def telegram(row):
    return {k: row[k] for k in KEYS}


def programs():
    return [dict(id=k, label=v[0], description=v[1]) for k, v in PROGRAMS.items()]


class Turno(Control):
    faults = {**Control.faults, "CRC": "Trama sintética con error de integridad"}
    delivery_events = (*Control.delivery_events, "CRC")

    def __init__(self, folder, network, *, validation=False, reserved_run=None, workers=None):
        self.network = network
        super().__init__(folder, validation=validation, reserved_run=reserved_run, workers=workers)

    def commit(self):
        check(self.s["last"] is not None, "No se recibió la muestra de apertura. Verificá Tierra.")
        super().commit()
        self.network.changed.set()

    def receive(self, row, env):
        counters = self.s.setdefault("delivery", dict(lost=0, corrupted=0, duplicates=0, late=0))
        packet = encode_tm(telegram(row))
        if self.s["transport"] == "CRC":
            self.s["transport"] = None
            packet = packet[:-1] + bytes([packet[-1] ^ 1])
        response = self.network.transit(packet)
        if response is None:
            counters["lost"] += 1
            if not self.s.get("interrupted"):
                self.event(
                    "TIERRA", "Servicio de recepción sin respuesta. Última TM retenida.", "warn"
                )
            self.s["interrupted"] = True
            return None
        try:
            data = decode_tm(response)
            check(packet == response, "Eco fuera de secuencia.")
        except (ValueError, TypeError):
            counters["corrupted"] += 1
            self.s["interrupted"] = True
            self.event("CALIDAD", "Se descartó una trama terrestre inválida.", "warn")
            return None
        if self.s.get("interrupted"):
            self.event("TIERRA", f"Recepción comprobada en TM {data['seq']}.")
        self.s["interrupted"] = False
        if data["received"] - data["utc"] > 5000:
            counters["late"] += 1
        if self.rows and self.rows[-1]["seq"] == data["seq"]:
            counters["duplicates"] += 1
        instant = (data["utc"] - ZERO) // 1000
        position = env if instant == env["t"] else self.geo.at(instant, self.s)
        data["geo"] = {k: position[k] for k in ("lat", "lon", "el", "sunlit")}
        return data

    def call(self, env, op, payload):
        # Sin acuse terreno se suspende la transferencia. La nave sigue calculando su estado.
        task = self.s["ship"].get("task")
        if task and task["state"] == "SENDING" and op == "tick":
            probe = f"SOCL-PAY/{self.s['run']}/{self.s['t']}".encode()
            env = dict(env, receiver=self.network.transit(probe) == probe)
        return super().call(env, op, payload)

    def dispatch(self, c):
        if not c.get("uploaded") and not self.network.uplink(self.s, c):
            self.phase(
                c,
                "RECHAZADO",
                "Sin supervisión del receptor de tierra. Revisar disponibilidad y telemetría.",
            )
            return
        super().dispatch(c)

    def submit(self, data):
        super().submit(data)
        for c in self.s["commands"][-len(data["items"]) :]:
            if c["code"] == "PAY_ACQUIRE":
                v = self.s["last"]["values"]
                check(
                    v["ADCS_MODE"] == "NADIR" and v["ADCS_TRACK"],
                    "Confirmá NADIR estable antes de reservar la adquisición.",
                )
                check(
                    v["OBC_PAY_PROC"] and v["OBC_MODE"] == "NOMINAL",
                    "La plataforma no permite adquirir.",
                )
                check(
                    not any(
                        p["at"] <= c["at"]
                        and p["status"] in ("SOLICITADO", "APROBADO", "EN COLA")
                        and (
                            (p["code"] == "ADCS_MODE" and p["args"]["mode"] != "NADIR")
                            or (
                                p["code"] == "EPS_CHANNEL"
                                and p["args"]["channel"] == "PAY"
                                and not p["args"]["enabled"]
                            )
                        )
                        for p in self.s["commands"]
                    ),
                    "El plan previo compromete el apuntamiento o la alimentación.",
                )
            if c["code"] == "PAY_DOWNLINK":
                check(
                    self.s["last"]["values"]["OBC_MODE"] == "NOMINAL",
                    "La descarga requiere modo nominal.",
                )

    def process(self, data, roles):
        if self.action == "release":
            from socl.avanzado.control import find

            cmd = find(self.s["commands"], data.get("id"))
            if cmd["code"] == "PAY_ACQUIRE" and cmd["at"] > self.s["t"]:
                check(self.network.uplink(self.s, cmd), "No se puede supervisar la carga del plan.")
        super().process(data, roles)

    def exercise(self, data):
        key = data.get("scenario", "libre")
        check(isinstance(key, str) and key in PROGRAMS, "Programa desconocido.")
        check(
            self.network.run == self.store.run
            and self.network.cursor == self.store.total
            and not self.network.failure,
            "Esperá la distribución de todas las recepciones antes de cambiar de ciclo.",
        )
        check(
            all(
                not c.get("native") or self.network.acks.get(c["native"], 0) == len(c["history"])
                for c in self.s["commands"]
            ),
            "Faltan acuses del historial nativo.",
        )
        super().exercise(data)
        self.s["scenario"] = key
        for code, at in PROGRAMS[key][2]:
            self.s["tasks"].append(dict(fault=code, at=at, done=False))
        self.event("INSTRUCTOR", key, private=True)

    def apply(self, roles, d):
        if self.action == "import":
            raise Forbidden("Usá las mediciones de la sesión activa.")
        super().apply(roles, d)
        if self.action == "finish":
            for c in self.s["commands"]:
                if c["status"] not in FINAL:
                    self.phase(c, "INTERRUMPIDO", "Fin de ejercicio sin verificación.")

    def native(self, actor, roles, data):
        """La identidad procede de la sesión comprobada, nunca del cuerpo de un POST de usuario."""
        with self.lock:
            self.store.verify()
            check("controller" in roles, "Control requerido.")
            check(data["run"] == self.store.run, "Otro ejercicio.")
            live = self.store.state
            check(not live["closed"], "Ejercicio cerrado.")
            check(
                not any(c.get("native") == data["id"] for c in live["commands"]),
                "Solicitud ya tramitada.",
            )
            self.s = deepcopy(live)
            self.begin(actor, "order")
            try:
                self.submit(dict(items=[dict(code=data["code"], args=data["args"])]))
                c = self.s["commands"][-1]
                c["native"] = data["id"]
                c["source"] = "Yamcs"
                self.event("YAMCS", "Solicitud nativa · " + data["id"], ref=c["id"])
                if not c["critical"]:
                    self.action = "release"
                    self.process(dict(id=c["id"]), roles)
            except Invalid as exc:
                self.s = live
                self.begin(actor, "rechazo")
                self.event("YAMCS", "Petición rechazada · " + str(exc), "warn")
                self.commit()
                raise
            self.action = "yamcs"
            self.commit()
            return c["id"]

    def view(self, roles):
        with self.lock:
            result = super().view(roles)
            s = self.store.state
            teacher = "instructor" in roles
            info = self.network.status(s, self.store.total)
            info.update(
                scenario=s.get("scenario", "libre") if teacher or s["closed"] else "en curso",
                scenarios=programs() if teacher else [],
            )
            result["centro"] = info
            return result

    def _context(self):
        s = self.store.state
        contacts, shadow = self.geo.calendar(s["t"])
        return dict(
            epoch=ZERO,
            contacts=contacts,
            eclipses=shadow,
            previous=s["previous"],
            commands=[
                {k: c[k] for k in ("id", "code", "at", "end", "status", "station")}
                for c in s["commands"]
            ],
            projection=projection(s, shadow, s["commands"], contacts, geo=self.geo),
            now=self.geo.at(s["t"], s),
            centro=self.network.status(s, self.store.total),
        )

    def engineering(self):
        with self.lock:
            return dict(super().engineering(), context=self._context())

    def interval(self, start, end):
        with self.lock:
            check(
                integer(start, ZERO - 86400000, ZERO + 10**12)
                and integer(end, start, ZERO + 10**12),
                "Intervalo UTC inválido.",
            )
            rows = self.store.receptions(start=start, end=end, limit=12001)
            result = self.engineering()
            result.update(rows=rows[:12000], clipped=len(rows) > 12000)
            return result
