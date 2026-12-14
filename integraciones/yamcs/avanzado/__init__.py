"""Puerto local de Yamcs para turnos. No ejecuta comandos ni accede a la misión."""

import base64
import hashlib
import hmac
import http.client
import json
import re
import secrets
import threading
import time
from contextlib import closing
from socket import socket
from urllib.parse import urlencode

from integraciones.continuidad.custodia import private
from integraciones.ingenieria import decode_tm, encode_tm
from integraciones.ingenieria.perfil import check
from socl.avanzado.nave import validar
from socl.avanzado.reglas import ROLES

from .instancia import (
    BASE,
    CAMPUS,
    OPERATIONS,
    PORT,
    VALIDATION,
    compact,
    identity,
    launch,
    prepare,
    safe,
    write,
)

UID = re.compile(r"[a-f0-9]{8}(?:-[a-f0-9]{4}){3}-[a-f0-9]{12}")


class Centro:
    def __init__(self, validation=False, *, campus=False):
        check(
            type(validation) is type(campus) is bool and not (validation and campus),
            "Los ámbitos de práctica y validación son excluyentes.",
        )
        self.validation = validation
        self.campus = campus
        self.host = CAMPUS if campus else VALIDATION if validation else OPERATIONS
        self.url = f"http://{self.host}:{PORT}"
        self.home = BASE / ("yamcs-campus" if campus else "yamcs-ensayo" if validation else "yamcs")
        self.run = None
        self.process = None
        self.lock = threading.RLock()
        self.scope = {}
        self.readers = {}
        self._channel = None
        self._heartbeat = None
        self._monitor = None
        self._token = None
        self._refresh = None
        self._expire = 0

    @property
    def activo(self):
        return self.process is not None and self.process.poll() is None

    def configurar(self):
        """Alta exclusiva en el proveedor del ámbito. Los ensayos usan una copia restaurada."""
        with self.lock:
            check(not self.activo, "Primero detené Yamcs del turno.")
            identity(private(safe(self.home)), self.host, self.validation)

    def _path(self, name):
        check(self.run is not None, "Falta el turno en Yamcs.")
        return safe(self.home / "data" / self.run / "canal" / name)

    def _pack(self, name, body):
        key = self._channel
        check(key is not None, "Canal de Yamcs cerrado.")
        return hmac.digest(key, f"{self.run}/{name}\n".encode() + body, "sha256") + body

    def _publish(self, name, data):
        write(self._path(name), self._pack(name, compact(data)))

    def _read(self, name):
        path = self._path(name)
        check(32 < path.stat().st_size <= 65536, "Tamaño de mensaje Yamcs inválido.")
        msg = path.read_bytes()
        check(hmac.compare_digest(msg, self._pack(name, msg[32:])), "Mensaje sin autenticar.")
        return json.loads(msg[32:])

    def roles(self, uid, roles):
        """La autorización del puesto es transitoria y exclusiva del ejercicio en esta instancia."""
        check(isinstance(uid, str) and UID.fullmatch(uid), "Identidad no nominativa.")
        with self.lock:
            now = int(time.time() * 1000)
            self.scope = {k: v for k, v in self.scope.items() if v > now}
            self.readers = {k: v for k, v in self.readers.items() if v["until"] > now}
            valid = (
                isinstance(roles, (list, tuple))
                and roles
                and all(isinstance(r, str) and r in ROLES for r in roles)
                and len(roles) == len(set(roles))
                and (
                    len(roles) == 1
                    or not set(roles) & {"director", "observer", "security", "instructor"}
                )
            )
            controller = bool(valid and "controller" in roles)
            if valid:
                old = self.readers.get(uid)
                # Un permiso retirado y concedido de nuevo no resucita la sesión anterior.
                epoch = (
                    old["epoch"]
                    if old and old["controller"] == controller
                    else secrets.token_hex(16)
                )
                self.readers[uid] = {
                    "until": now + 300000,
                    "epoch": epoch,
                    "controller": controller,
                }
            else:
                self.readers.pop(uid, None)
            if controller:
                self.scope[uid] = now + 300000
            else:
                self.scope.pop(uid, None)
            if self.activo:
                self._publish("lectores.json", self.readers)
                self._publish("activos.json", self.scope)

    def iniciar(self, run):
        check(
            isinstance(run, str) and re.fullmatch("[a-f0-9]{12}", run), "Turno de Yamcs inválido."
        )
        with self.lock:
            if self.activo:
                check(self.run == run, "Cambiá de turno con reiniciar.")
                return self.process.pid
            with socket() as probe:
                probe.bind((self.host, PORT))
            self.run = run
            self._heartbeat = None
            self._token = self._refresh = None
            self._expire = 0
            keys, *jvm = prepare(self.home, self.host, run)
            self._channel = bytes.fromhex(keys["channel"])
            self._monitor = keys["monitor"]
            progress = self._path("avance.json")
            if not progress.exists():
                self._publish(
                    "avance.json", dict(packets=0, seq=None, utc=None, received=None, wall=None)
                )
            self._read("avance.json")
            self._publish("lectores.json", self.readers)
            self._publish("activos.json", self.scope)
            self.process = launch(self.home, self.host, *jvm)
            return self.process.pid

    def detener(self):
        with self.lock:
            if self.activo:
                self._publish("lectores.json", {})
                self._publish("activos.json", {})
                write(self.home / "detener", str(self.process.pid).encode())
                self.process.wait(timeout=35)
            self.process = None
            self._channel = None
            self._monitor = None
            self._token = self._refresh = None
            self._expire = 0

    def reiniciar(self, run):
        with self.lock:
            self.detener()
            return self.iniciar(run)

    def _authenticate(self):
        # Un único sujeto técnico de lectura para las comprobaciones internas.
        # POST local al emisor de Yamcs. Este flujo nunca recibe credenciales de Keycloak.
        while True:
            body = (
                dict(grant_type="refresh_token", refresh_token=self._refresh)
                if self._refresh
                else dict(grant_type="password", username="monitor_socl", password=self._monitor)
            )
            with closing(http.client.HTTPConnection(self.host, PORT, timeout=3)) as c:
                c.request(
                    "POST",
                    "/auth/token",
                    urlencode(body),
                    {
                        "Content-Type": "application/x-www-form-urlencoded",
                        "Accept": "application/json",
                    },
                )
                response = c.getresponse()
                if self._refresh and response.status in (400, 401):
                    self._refresh = None
                    continue
                if response.status != 200:
                    raise RuntimeError(f"Monitor de Yamcs sin acceso (HTTP {response.status}).")
                data = json.loads(response.read())
            token = data.get("access_token", data.get("accessToken"))
            refresh = data.get("refresh_token", data.get("refreshToken"))
            ttl = data.get("expires_in", data.get("expiresIn"))
            check(
                isinstance(token, str)
                and token
                and isinstance(refresh, str)
                and refresh
                and type(ttl) is int
                and 0 < ttl <= 60,
                "Sesión técnica inválida.",
            )
            self._token, self._refresh = token, refresh
            self._expire = time.monotonic() + max(1, ttl - 5)
            return

    def api(self, route):
        """GET local de lectura. No acepta rutas absolutas, redirecciones ni credenciales externas."""
        with self.lock:
            check(route.startswith("/api/") and self.activo, "Servidor Yamcs fuera de servicio.")
            for attempt in range(2):
                if not self._token or time.monotonic() >= self._expire:
                    self._authenticate()
                with closing(http.client.HTTPConnection(self.host, PORT, timeout=3)) as c:
                    c.request(
                        "GET",
                        route,
                        headers={
                            "Authorization": "Bearer " + self._token,
                            "Accept": "application/json",
                        },
                    )
                    response = c.getresponse()
                    if response.status == 401 and not attempt:
                        self._token = None
                        continue
                    if response.status != 200:
                        raise RuntimeError(
                            f"Consulta de Yamcs no disponible (HTTP {response.status})."
                        )
                    return json.loads(response.read())

    def reloj(self, now, contacto=True, servicio=True):
        """Reloj simulado y disponibilidad de tierra. No emite una recepción de vuelo."""
        check(
            type(now) is int
            and 0 < now <= 4102444799999
            and type(contacto) is type(servicio) is bool,
            "Reloj o indicadores de recepción inválidos.",
        )
        with self.lock:
            check(self.activo, "Servidor Yamcs fuera de servicio.")
            stamp = int(time.time() * 1000)
            last = self._heartbeat
            if last and last[:3] == (now, contacto, servicio) and 0 <= stamp - last[3] < 2000:
                return
            self._publish(
                "reloj.json", dict(now=now, contact=contacto, service=servicio, stamp=stamp)
            )
            self._heartbeat = (now, contacto, servicio, stamp)

    def entregar(self, row):
        data = encode_tm(row)
        check(decode_tm(data) == row, "La copia de telemetría difiere de la entrega.")
        with self.lock:
            check(self.activo, "Servidor Yamcs fuera de servicio.")
            number = self._read("avance.json")["packets"] + 1
            name = f"entrada/{number}.tm"
            frame = self._pack(name, data)
            path = self._path(name)
            if path.exists():
                check(hmac.compare_digest(path.read_bytes(), frame), "Otra entrega sin confirmar.")
            else:
                write(path, frame)
            end = time.monotonic() + 4
            while self.activo and time.monotonic() < end:
                if not path.exists() and self._read("avance.json")["packets"] == number:
                    return number
                time.sleep(0.004)
            raise RuntimeError(
                "Yamcs sin confirmar la entrega. Comprobá el cursor antes de reintentar."
            )

    def _pending(self):
        return [
            p.stem
            for p in sorted(self._path("pedidos").glob("*.json"))
            if not self._path("aceptados/" + p.name).exists()
        ]

    def solicitudes(self):
        with self.lock:
            if not self.activo:
                return []
            result = []
            for key in self._pending():
                check(re.fullmatch("[0-9a-f]{64}", key), "Identificador de solicitud inválido.")
                req = self._read("pedidos/" + key + ".json")
                check(
                    req["run"] == self.run
                    and req["id"] == key
                    and UID.fullmatch(req["uid"])
                    and hashlib.sha256(base64.b64decode(req.pop("cid"), validate=True)).hexdigest()
                    == key,
                    "Solicitud incompatible con el ejercicio.",
                )
                try:
                    validar(req["code"], req["args"])
                except ValueError:
                    self.confirmar(key, "Rechazado", "Argumentos fuera del catálogo.", True, False)
                    continue
                result.append(req)
            return sorted(result, key=lambda r: r["issued"])

    def ultimo(self, id):
        check(re.fullmatch("[0-9a-f]{64}", id), "Identificador de acuse inválido.")
        with self.lock:
            name = f"aceptados/{id}.json"
            if not self._path(name).exists():
                return None
            result = self._read(name)
            check(
                hashlib.sha256(base64.b64decode(result.pop("cid"), validate=True)).hexdigest()
                == id,
                "Acuse ajeno a la solicitud.",
            )
            return result

    def confirmar(self, id, estado, detalle, final=False, ok=True):
        check(
            re.fullmatch("[0-9a-f]{64}", id)
            and re.fullmatch("[A-Za-z]{1,35}", estado)
            and isinstance(detalle, str)
            and len(detalle) <= 160
            and type(ok) is type(final) is bool,
            "Respuesta de turno inválida.",
        )
        with self.lock:
            request = self._read(f"pedidos/{id}.json")
            check(
                request["run"] == self.run and request["id"] == id, "Respuesta para otro ejercicio."
            )
            ack = dict(cid=request["cid"], estado=estado, detalle=detalle, ok=ok, final=final)
            self._publish(f"acuse/{time.time_ns():020}-{secrets.token_hex(4)}.json", ack)
            self._publish(f"aceptados/{id}.json", ack)

    def estado(self):
        status = dict(
            available=False,
            run=self.run,
            url=self.url,
            packets=0,
            seq=None,
            utc=None,
            received=None,
            wall=None,
            alarms=0,
            tc_pending=0,
        )
        with self.lock:
            if not self.activo:
                return status
            try:
                progress = self._read("avance.json")
                progress.pop("ranges", None)
                status.update(progress, tc_pending=len(self._pending()))
                links = self.api("/api/links/austral")["links"]
                alarms = self.api("/api/processors/austral/realtime/alarms").get("alarms", [])
                status.update(
                    available=len(links) == 2 and all(p["status"] == "OK" for p in links),
                    alarms=len(alarms),
                )
            except (KeyError, OSError, ValueError, RuntimeError, http.client.HTTPException):
                pass
        return status
