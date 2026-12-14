"""Fronteras del puesto. El único libro sigue perteneciendo a Control."""

import re
import threading
import time
from copy import deepcopy

from socl.avanzado.archivo import Invalid, check, wall
from socl.avanzado.control import FINAL
from socl.avanzado.plan import ZERO

from .turno import telegram

ACK = {
    "SOLICITADO": "Solicitado",
    "APROBADO": "Aprobado",
    "EN COLA": "Cola",
    "TRANSMITIDO": "Transmitido",
    "RECIBIDO": "Recibido",
    "ACEPTADO": "Aceptado",
    "EJECUTADO": "Ejecutado",
    "VERIFICADO": "Verificado",
    "RECHAZADO": "Rechazado",
    "TIEMPO AGOTADO": "Vencido",
    "CANCELADO": "Cancelado",
    "INTERRUMPIDO": "Interrumpido",
    "SIN ACUSE": "SinAcuse",
}


class Red:
    def __init__(self, tierra, yamcs, access, *, validation=False, interactive=False):
        self.ground = tierra
        self.server = yamcs
        self.access = access
        self.validation = validation
        self.interactive = interactive
        self.url = (
            "http://127.0.0.16:18090/"
            if getattr(yamcs, "host", None) == "127.0.0.16"
            else f"http://127.0.0.{9 if validation else 8}:18090/"
        )
        self.changed = threading.Event()
        self.shutdown = threading.Event()
        self.sessions = {}
        self.auth = threading.RLock()
        self.dispatch = threading.RLock()
        self.roles = {}
        self.refresh = {}
        self.probe_due = 0
        self.y = {}
        self.run = None
        self.cursor = 0
        self.acks = {}
        self.failure = None
        self.last_ok = None
        self.thread = None
        self.service_errors = 0

    def transit(self, data):
        try:
            return self.ground.transita(data)
        except (OSError, RuntimeError, TimeoutError, ValueError):
            return None

    def uplink(self, s, c):
        if s["t"] - s["last"]["t"] > 15 and c["code"] not in ("SYS_QUERY", "COMMS_SELECT"):
            return False
        probe = f"SOCL-CHECK/{s['run']}/{s['t']}/{c['id']}".encode()
        return self.transit(probe) == probe

    def bind(self, sid, account, expires, roles):
        with self.auth:
            self.sessions[sid] = (account, expires)
            if self.roles.get(account.sub) != roles or time.monotonic() >= self.refresh.get(
                account.sub, 0
            ):
                self.server.roles(account.sub, roles)
                self.roles[account.sub] = list(roles)
                self.refresh[account.sub] = time.monotonic() + 60

    def drop(self, sid=None):
        with self.auth:
            for key in [sid] if sid else list(self.sessions):
                current = self.sessions.pop(key, None)
                if not current:
                    continue
                uid = current[0].sub
                if all(a.sub != uid for a, _ in self.sessions.values()):
                    self.server.roles(uid, [])
                    self.roles.pop(uid, None)
                    self.refresh.pop(uid, None)

    def authorize(self, uid):
        with self.auth:
            entries = list(self.sessions.items())
        for sid, (account, expiry) in entries:
            if account.sub != uid:
                continue
            try:
                check(time.monotonic() < expiry, "Sesión vencida.")
                account.check()
                actor, roles = self.access.resolve(uid, account.role)
                check("controller" in roles, "Falta Control.")
                with self.auth:
                    if sid in self.sessions:
                        return actor, roles
            except (ValueError, TypeError, KeyError, OSError):
                self.drop(sid)
        raise Invalid("Control de turno sin sesión vigente.")

    def _context(self, s):
        sites = {code: not (x["failed"] or x["maintenance"]) for code, x in s["stations"].items()}
        health = s.get("delivery", {})
        self.ground.contexto(
            contacto=s["previous"] != "los",
            disponible=bool(s["station"]),
            estacion=s["station"] or "NINGUNA",
            edad=s["t"] - s["last"]["t"],
            errores=health.get("corrupted", 0) + self.service_errors,
            sitios=sites,
        )

    def status(self, s, total):
        g = self.ground.estado()
        z = g.get("zabbix", {})
        w = g.get("wazuh", {})
        ts = g.get("sonda")
        fresh = bool(ts and -2000 <= wall() - ts <= 15000)
        healthy = bool(g.get("activo") and fresh)
        available = bool(g.get("servicio") and healthy and not s.get("interrupted"))
        gap = max(0, total - self.cursor) if self.run == s["run"] else total
        enabled = bool(
            self.y.get("available") and self.y.get("run") == s["run"] and not self.failure
        )
        archived = available and g.get("ultimo") is None and s["previous"] == "contact"
        if not healthy:
            signal = "Sonda de recepción sin datos"
        elif not g.get("servicio"):
            signal = "Servicio terrestre caído"
        elif s.get("interrupted"):
            signal = "Esperando nueva trama de recuperación"
        elif archived:
            signal = "Receptor listo · última TM de archivo"
        elif s["previous"] == "los":
            signal = "LOS previsto"
        elif s["previous"] == "unassigned":
            signal = "Sin estación utilizable"
        elif s["previous"] == "unexpected":
            signal = "Falta telemetría en contacto"
        else:
            signal = "Recepción confirmada"
        services = {
            "receiver": dict(
                available=available,
                connected=available and s["previous"] == "contact" and not archived,
                archived=archived,
                received_at=g.get("ultimo") or s["last"]["wall"],
                last_seq=s["last"]["seq"],
                status=signal,
            ),
            "yamcs": dict(
                available=enabled,
                connected=enabled and gap == 0,
                received_at=self.last_ok,
                last_seq=self.y.get("seq") if enabled else None,
                status=self.failure
                or (f"{gap} pendientes" if gap else "Al día" if enabled else "Sin confirmar"),
                url=self.url,
            ),
            "zabbix": dict(
                available=healthy and bool(z.get("valid")),
                connected=healthy and z.get("valid") is True,
                status="Problema activo"
                if z.get("problem")
                else "Sin problema"
                if z.get("valid")
                else "Sin muestra vigente",
            ),
            "wazuh": dict(
                available=healthy and bool(w.get("agente")),
                connected=healthy and bool(w.get("agente")),
            ),
            "keycloak": dict(available=True, connected=True, status="Sesión comprobada"),
        }
        return dict(
            validation=self.validation,
            interactive=self.interactive,
            services=services,
            ground=g,
            yamcs_url=self.url,
            yamcs=self.y if enabled else {},
            backlog=gap,
            delivery=s.get("delivery", {}),
            age=s["t"] - s["last"]["t"],
            source=s["run"],
            host_age_ms=max(0, wall() - s["last"]["wall"]),
        )

    def _open(self, run):
        if self.run and self.run != run:
            self.server.detener()
            self.run = None
        self.server.iniciar(run)
        self.run = run
        self.cursor = 0
        self.acks.clear()
        self.y = {}

    def _transfer(self, control):
        with control.lock:
            control.store.verify()
            s = control.store.state
            total = control.store.total
            self._context(s)
        if self.run != s["run"]:
            self._open(s["run"])
        if not self.server.activo:
            self.failure = "Reiniciando el servidor de archivo"
            self.server.iniciar(self.run)
        if (
            not self.failure
            and self.y.get("packets") == total
            and self.y.get("available")
            and time.monotonic() < self.probe_due
        ):
            y = self.y
        else:
            y = self.server.estado()
            self.probe_due = time.monotonic() + 2
        check(y["available"] and y["run"] == self.run, "Servidor no disponible.")
        count = y["packets"]
        check(type(count) is int and 0 <= count <= total, "Recuento de archivo incompatible.")
        self.cursor = count
        if self.cursor < total:
            with control.lock:
                if control.store.run != self.run:
                    return
                batch = control.store.receptions(offset=self.cursor, limit=min(32, total - count))
            for row in batch:
                if self.shutdown.is_set():
                    return
                accepted = self.server.entregar(telegram(row))
                check(accepted == self.cursor + 1, "Acuse de transporte no consecutivo.")
                self.cursor = accepted
                self.last_ok = wall()
            y = self.server.estado()
            check(y["available"] and y["packets"] == self.cursor, "Archivo sin confirmar.")
            if self.cursor < total:
                self.changed.set()
        self.server.reloj(
            ZERO + s["t"] * 1000,
            contacto=s["previous"] != "los",
            servicio=bool(self.ground.estado().get("servicio") and not s.get("interrupted")),
        )
        self.y = {
            k: y.get(k)
            for k in ("available", "run", "seq", "utc", "packets", "alarms", "tc_pending", "url")
        }
        self.failure = None
        for data in self.server.solicitudes():
            self._request(control, data)
        with control.lock:
            if control.store.run != self.run:
                return
            commands = deepcopy([c for c in control.store.state["commands"] if c.get("native")])
        for c in commands:
            self._reply(c)

    def _request(self, control, data):
        key = data.get("id")
        check(
            isinstance(key, str) and re.fullmatch("[0-9a-f]{64}", key), "Solicitud no identificada."
        )
        with control.lock:
            already = any(c.get("native") == key for c in control.store.state["commands"])
        if already:
            return
        try:
            check(data.get("run") == self.run, "Ejercicio vencido.")
            check(
                type(data.get("issued")) is int and -2000 <= wall() - data["issued"] <= 30000,
                "Petición vencida.",
            )
            actor, roles = self.authorize(data["uid"])
            control.native(actor, roles, data)
        except (Invalid, TypeError, KeyError):
            self.access.audit("yamcs", "Petición denegada · " + key)
            self.server.confirmar(
                key,
                "Rechazado",
                "Control denegó la solicitud o venció la autorización.",
                final=True,
                ok=False,
            )

    def _reply(self, c):
        key = c["native"]
        if key not in self.acks:
            previous = self.server.ultimo(key)
            self.acks[key] = 0
            if previous:
                for i, step in enumerate(c["history"], 1):
                    if previous["estado"] == ACK[step["status"]]:
                        self.acks[key] = i
        for n, item in enumerate(c["history"], 1):
            if self.acks.get(key, 0) >= n:
                continue
            state = item["status"]
            detail = f"{c['id']} · T+{item['t']} · {item['reason']}"
            self.server.confirmar(
                key,
                ACK[state],
                detail[:160],
                final=state in FINAL,
                ok=state not in (FINAL - {"VERIFICADO"}) and state != "SIN ACUSE",
            )
            self.acks[key] = n

    def start(self, control):
        self._open(control.store.run)

        def poll():
            while not self.shutdown.is_set():
                self.changed.wait(0.4)
                self.changed.clear()
                if self.shutdown.is_set():
                    break
                try:
                    with self.dispatch:
                        self._transfer(control)
                    with self.auth:
                        sessions = list(self.sessions.items())
                    for sid, (_, expiry) in sessions:
                        if time.monotonic() >= expiry:
                            self.drop(sid)
                except Exception as exc:
                    if not self.failure:
                        self.service_errors += 1
                        print(
                            "Distribución pendiente. Revisá el consumidor.",
                            type(exc).__name__,
                            flush=True,
                        )
                    self.failure = "Sin acuse de distribución"
                    self.shutdown.wait(1)

        self.thread = threading.Thread(target=poll, name="distribucion", daemon=True)
        self.thread.start()
        self.changed.set()

    def restart(self):
        with self.dispatch:
            self.server.reiniciar(self.run)
            self.y = {}
            self.changed.set()

    def close(self):
        self.shutdown.set()
        self.changed.set()
        if self.thread:
            self.thread.join(timeout=40)
            if self.thread.is_alive():
                raise RuntimeError("El distribuidor aún está ocupado.")
        try:
            self.drop()
        finally:
            self.server.detener()
