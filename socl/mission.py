"""ÑANDÚ-1. Simulación determinista y control de misión, sin adaptador de radio."""

from contextlib import contextmanager
from threading import Event, Thread

from . import enlace, nandu
from .flight import EPOCH, Flight
from .ipc import SegmentFault
from .nandu import CAPACITY_WH, COMMANDS, integrate, power
from .segmento import Segment

# Conservar las importaciones públicas de la primera etapa.
__all__ = ["Mission", "Rejected", "CAPACITY_WH", "COMMANDS", "integrate", "power"]

RATES = {"PAUSE": 0, "RUN": 1, "X10": 10, "X60": 60}
TRAINING = {"HEATER_FAULT", "STEP60", "NEXT_PASS"}
MAX_T = 30 * 86400


class Rejected(ValueError):
    def __init__(self, message, reason="interlock"):
        super().__init__(message)
        self.reason = reason


class Mission:
    def __init__(self, archive, *, modular=False):
        self.store = archive
        self.flight = Flight()
        self.stopped = Event()
        self.fault = None
        self.thread = None
        self.segment = None
        try:
            self.verified = archive.verify()
            if modular:
                self.segment = Segment()
                archive.run_id = self.segment.run_id
            self._initialize()
        except BaseException:
            self.close()
            raise

    @property
    def run_id(self):
        return self.store.run_id

    def _initialize(self):
        archive = self.store
        with archive.transaction() as s:
            if "t" not in s:
                s.update(
                    t=0,
                    epoch=int(EPOCH.timestamp() * 1000),
                    rev=0,
                    wh=73.0,
                    temp=23.0,
                    heater=False,
                    safe=False,
                    link=None,
                    alarm=None,
                    tm=None,
                    rate=0,
                )
                archive.event(s, "INICIO", "ÑANDÚ-1 · simulador inicializado")
                self.receive(s, self.flight.at(0))
                self.advance(s, 60)
            else:
                s["rate"] = 0
                s["rev"] += 1
                archive.event(s, "REINICIO", "Checkpoint recuperado · reloj en pausa")

            if self.segment:
                archive.event(s, "SEGMENTO", "ÑANDÚ-1 y enlace en procesos locales")

    def cycle(self, request, window):
        if self.segment:
            return self.segment.cycle(request, window)
        state, data = nandu.simulate(**request)
        return state, enlace.receive(data, window)

    def receive(self, s, geo, *, dt=0, light=False, contact=False, command=None):
        t = s["t"] + dt
        request = dict(
            state={k: s[k] for k in nandu.STATE},
            dt=dt,
            light=light,
            contact=contact,
            command=command,
            sample=geo["sunlit"] if geo else None,
        )
        window = enlace.geometry(geo, t, s["epoch"], s["heads"]["tm"][0] + 1)
        state, tm = self.cycle(request, window)
        s.update(state, t=t)
        if geo is None:
            return
        link = tm["station"] if tm else None
        if s["link"] != link:
            if s["link"]:
                self.store.event(s, "LOS", f"Fin del enlace con {s['link']}")
            if link and s["t"] == 0:
                self.store.event(s, "ENLACE INICIAL", f"{link} · pase ya en curso")
            elif link:
                self.store.event(s, "AOS", f"Adquisición de señal en {link}")
            s["link"] = link
        if not link:
            return
        soc = s["wh"] / CAPACITY_WH
        self.store.append(s, "tm", tm)
        s["tm"] = tm
        if tm["mode"] == "SAFE" and not s["alarm"]:
            cause = (
                "THM-01 · Calefactor trabado"
                if tm["heater"]
                else "EPS-01 · Reserva baja"
                if soc <= 0.25
                else "OPS-01 · Modo seguro"
            )
            s["alarm"] = dict(cause=cause, since=tm["utc"], ack=None)
            self.store.event(s, "ALARMA", cause, severity="critical")
        if tm["mode"] == "NOMINAL" and s["alarm"]:
            self.store.event(s, "CIERRE", f"{s['alarm']['cause']} · retorno confirmado por TM")
            s["alarm"] = None

    def advance(self, s, target):
        """Integración por tramos. No inventar tramas en los huecos de cobertura."""
        target = min(MAX_T, target)
        windows = self.flight.passes(s["t"])
        t = s["t"]
        ends = {w[k] for w in windows for k in ("aos", "los") if t < w[k] <= target}
        stops = []
        while t < target:
            in_view = any(w["aos"] <= t < w["los"] for w in windows)
            dt = 2 if in_view else 10
            nt = min([target, t + dt, *(edge for edge in ends if edge > t)])
            stops.append((nt, in_view))
            t = nt
        lights = self.flight.sunlight([t - 1 for t, _ in stops])
        for (nt, in_view), light in zip(stops, lights, strict=True):
            geo = self.flight.at(nt) if in_view or nt in ends or nt == target else None
            self.receive(s, geo, dt=nt - s["t"], light=light, contact=in_view)
        if target >= MAX_T:
            s["rate"] = 0

    @contextmanager
    def _operation(self):
        # Si falla un hijo, revertir primero TODO el avance o TC. Mantener el bloqueo
        # hasta publicar la pausa y el diagnóstico en una transacción distinta.
        with self.store.lock:
            try:
                if self.segment and not self.fault:
                    self.segment.check()
                with self.store.transaction() as s:
                    yield s
            except SegmentFault as exc:
                self._stop_segment(exc)
                raise

    def _stop_segment(self, exc):
        self.fault = f"{exc} Control bloqueado. Reiniciá el escenario."
        with self.store.transaction() as s:
            s["rate"] = 0
            self.store.event(s, "FALLO IPC", str(exc), severity="critical")

    def action(self, actor, role, code, rev):
        with self._operation() as s:
            try:
                if self.fault:
                    raise Rejected("Motor detenido. Revisá la consola local.", "stopped")
                if role != "operador":
                    raise Rejected("El rol de observador es de solo lectura.", "role")
                if type(rev) is not int or rev != s["rev"]:
                    raise Rejected("Cambió el estado de control. Actualizá la vista.", "revision")
                if code not in COMMANDS | TRAINING | set(RATES) | {"ACK", "VERIFY"}:
                    raise Rejected("Acción fuera del catálogo.", "catalog")
                self._execute(s, actor, code)
                s["rev"] += 1
                return s["rev"]
            except Rejected as exc:
                self.store.event(
                    s,
                    "RECHAZO",
                    f"{code} · {exc}",
                    actor,
                    "warn",
                    reason=exc.reason,
                )
                error = exc
        # Publicar el rechazo después del commit para no perder la auditoría.
        raise error

    def _execute(self, s, actor, code):
        log = self.store.event
        if code == "VERIFY":
            self.verified = self.store.verify()
            log(s, "INTEGRIDAD", "Archivo y cuentas verificados", actor)
        elif code in RATES:
            if s["t"] == MAX_T and RATES[code]:
                raise Rejected("Horizonte de 30 días completado.")
            s["rate"] = RATES[code]
            log(s, "RELOJ", f"Velocidad {s['rate']}×", actor)
        elif code in {"STEP60", "NEXT_PASS"}:
            if s["t"] == MAX_T:
                raise Rejected("Horizonte de 30 días completado.")
            target = s["t"] + 60
            if code == "NEXT_PASS":
                target = next(w["aos"] for w in self.flight.passes(s["t"]) if w["aos"] > s["t"])
                if target > MAX_T:
                    raise Rejected("Sin más pases en el escenario.")
            log(s, "EJERCICIO", f"{code} · avance hasta T+{min(target, MAX_T)} s", actor)
            s["rate"] = 0
            self.advance(s, target)
        elif code == "ACK":
            if not s["alarm"] or s["alarm"]["ack"]:
                raise Rejected("No hay alarma pendiente de reconocimiento.")
            s["alarm"]["ack"] = actor
            log(s, "ACK", s["alarm"]["cause"], actor)
        else:
            self.uplink(s, actor, code)

    def uplink(self, s, actor, code):
        geo = self.flight.at(s["t"])
        if not geo["link"]:
            raise Rejected("Fuera de contacto. Avanzá al próximo pase.", "no_contact")
        if code == "HEATER_FAULT":
            if s["safe"] or s["alarm"]:
                raise Rejected("El ejercicio requiere modo nominal.")
            log = "EJERCICIO"
        else:
            log = "TC ACEPTADO"
            if code == "SAFE" and s["safe"]:
                raise Rejected("Ya está en modo seguro.")
            if code in {"ISOLATE", "NOMINAL"}:
                if not s["alarm"] or not s["alarm"]["ack"]:
                    raise Rejected("Primero reconocé la alarma.")
                if code == "ISOLATE" and not s["heater"]:
                    raise Rejected("El calefactor ya está aislado.")
                if code == "NOMINAL" and (
                    s["heater"] or s["temp"] > 38 or s["wh"] < 0.35 * CAPACITY_WH
                ):
                    raise Rejected("Requiere calefactor aislado, ≤38 °C y batería ≥35 %.")
        ident = f"C{s['rev'] + 1:05}"
        self.store.event(
            s,
            log,
            f"{ident} · {code} · {geo['link']}",
            actor,
            tc_id=ident if code in COMMANDS else None,
        )
        self.receive(s, geo, command=code)
        if code in COMMANDS:
            expected = {
                "SAFE": ("mode", "SAFE"),
                "ISOLATE": ("heater", False),
                "NOMINAL": ("mode", "NOMINAL"),
            }[code]
            ok = s["tm"][expected[0]] == expected[1]
            self.store.event(
                s,
                "TC VERIFICADO" if ok else "TC FALLIDO",
                f"{ident} · {code} · TM #{s['tm']['seq']}",
                actor,
                "info" if ok else "critical",
                tc_id=ident,
                tm_seq=s["tm"]["seq"],
            )

    def view(self):
        with self.store.lock:
            s = self.store.read()
            t = s["t"]
            return dict(
                now=s["epoch"] + 1000 * t,
                t=t,
                epoch=s["epoch"],
                rate=s["rate"],
                rev=s["rev"],
                tm=s["tm"],
                alarm=s["alarm"],
                geo=self.flight.at(t),
                passes=self.flight.passes(t),
                track=self.flight.track(t),
                trend=self.store.rows("tm", 90)[::-1],
                events=self.store.rows("events", 60),
                counts={k: v[0] for k, v in s["heads"].items()},
                verified=self.verified,
                fault=self.fault,
            )

    def start(self):
        def loop():
            try:
                while not self.stopped.wait(1):
                    with self.store.lock:
                        if self.stopped.is_set() or self.fault:
                            return
                        if self.store.read()["rate"]:
                            with self._operation() as s:
                                self.advance(s, s["t"] + s["rate"])
                        elif self.segment:
                            try:
                                self.segment.check()
                            except SegmentFault as exc:
                                self._stop_segment(exc)
                                return
            except SegmentFault:
                return
            except Exception:
                self.fault = "Motor detenido por un error interno. Revisá la consola."
                raise

        self.thread = Thread(target=loop, name="mission-clock", daemon=True)
        self.thread.start()

    def close(self):
        self.stopped.set()
        if self.thread:
            self.thread.join()
        with self.store.lock:
            try:
                if self.segment:
                    self.segment.close()
            finally:
                self.flight.close()
                self.store.close()
