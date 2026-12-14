"""Transporte obligatorio por la estación Linux. Sin endpoint no hay entrega de la trama."""

import base64
import json
import math
import os
import secrets
import tempfile
import threading
import time
from contextlib import ExitStack, contextmanager
from copy import deepcopy
from pathlib import Path

from .acceso import Operator
from .ejercicio import endpoint, exercise_e, require, service, stamp
from .entorno import BASE7, BASE8, aula, private, safe
from .identidad import provider
from .terminal import interactive

EMPTY = {
    "activo": False,
    "servicio": False,
    "enlace": False,
    "proceso": False,
    "zabbix": {
        "valid": False,
        "problem": False,
        "age_s": None,
        "duration_ms": None,
        "dashboard": "",
        "value": None,
        "changed": 0,
        "metricas": {},
    },
    "wazuh": {"alerts": [], "agente": False},
    "sonda": None,
}


def now():
    return int(time.time() * 1000)


def wait_for(read, detail, limit=38):
    stop = time.monotonic() + limit
    while time.monotonic() < stop:
        value = read()
        if value:
            return value
        time.sleep(0.19)
    raise TimeoutError("Sin confirmación en la estación. " + detail)


def metrics(ctx, received, dropped):
    values = {"recibidos": received, "perdidos": dropped}
    if not ctx:
        return values
    values.update(
        contacto=int(ctx["contacto"]),
        disponible=int(ctx["disponible"]),
        edad_valida=int(ctx["edad"] is not None),
        errores=ctx["errores"],
    )
    if ctx["edad"] is not None:
        values["edad"] = int(ctx["edad"])
    for key, enabled in ctx["sitios"].items():
        name = {"COR": "cordoba", "USH": "ushuaia", "CAN": "canarias"}.get(
            key.upper(), key.lower().replace("ó", "o")
        )
        if name in ("cordoba", "ushuaia", "canarias"):
            values[name] = int(enabled)
    return values


class Estacion:
    def __init__(self, channel, dest, validation, directory=None):
        self._channel = channel
        self._dest = dest
        self._auth = directory
        self._op = Operator(directory) if directory else None
        self._validation = validation
        self._lock = threading.Lock()
        self._done = threading.Event()
        self._pause_probe = threading.Event()
        self._monitor = threading.Thread(target=self._poll, daemon=True, name="sonda-tierra")
        self._view = deepcopy(EMPTY)
        self._view.update(
            run_id=dest.name,
            validacion=validation,
            contexto={},
            recibidos=0,
            perdidos=0,
            ultimo=None,
            identidad={},
            recursos={},
            paquetes_tm=0,
            fallos_tm=0,
        )
        self._seen = set()
        self._audit_lock = threading.Lock()
        self._evidence = {}
        self._preserved = None
        self._used = False
        self._professional = False
        self._cyber = True
        self._bridges = {}
        self._view["interfaces"] = {
            "profesional": False,
            "terminal": bool(directory),
            "cyber": True,
            "wazuh": False,
            "zabbix": False,
        }

    def transita(self, payload):
        """Acepta de 1 a 2048 bytes. Una entrega inválida o ausente nunca se sustituye."""
        if not isinstance(payload, bytes) or not 1 <= len(payload) <= 2048:
            raise ValueError("Tamaño o tipo de trama no admitido.")
        received = None
        if not self._done.is_set():
            try:
                row = self._channel.call(
                    "trama", payload=base64.b64encode(payload).decode("ascii"), timeout=4
                )
                if row.get("payload"):
                    result = base64.b64decode(row["payload"], validate=True)
                    if result == payload:
                        received = result
            except (OSError, RuntimeError, ValueError, TypeError):
                pass
        with self._lock:
            ok = received is not None
            self._view["recibidos" if ok else "perdidos"] += 1
            if len(payload) == 954:
                self._view["paquetes_tm" if ok else "fallos_tm"] += 1
                if ok:
                    self._view["ultimo"] = now()
        return received

    def contexto(self, contacto, disponible, estacion, edad=None, errores=0, sitios=None):
        """Contexto comunicado por el control. La edad se mide en segundos de misión."""
        if edad is not None and (
            type(edad) not in (int, float) or not math.isfinite(edad) or not 0 <= edad < 2**63
        ):
            raise ValueError("Edad incompatible.")
        if type(errores) is not int or not 0 <= errores < 2**63:
            raise ValueError("Contador incompatible.")
        message = dict(
            contacto=bool(contacto),
            disponible=bool(disponible),
            estacion=str(estacion)[:60] if estacion else None,
            edad=edad,
            errores=errores,
            sitios={str(key)[:50]: bool(v) for key, v in (sitios or {}).items()},
        )
        with self._lock:
            self._view["contexto"] = message

    def estado(self):
        """Instantánea local. No bloquea a la espera de procesos, red ni proveedor."""
        with self._lock:
            view = deepcopy(self._view)
        z = view["zabbix"]
        stale = (
            self._done.is_set() or not view["sonda"] or not -2000 <= now() - view["sonda"] <= 8500
        )
        if z.get("measured"):
            z["age_s"] = now() // 1000 - z["measured"]
            z["valid"] = z["valid"] and -2 <= z["age_s"] <= 10
        if stale:
            view.update(activo=False, servicio=False, enlace=False, proceso=False)
            z.update(valid=False, metricas={})
            view["wazuh"]["agente"] = False
            view["interfaces"].update(zabbix=False, wazuh=False)
        return view

    def observacion(self, enabled):
        """Sólo la suscripción de la estación actual. El receptor y los agentes siguen activos."""
        if (
            type(enabled) is not bool
            or not self._professional
            or not self._cyber
            or self._done.is_set()
        ):
            raise PermissionError("Observación no disponible en esta copia.")
        if enabled:
            self._pause_probe.clear()
        else:
            self._pause_probe.set()

    def _poll(self):
        next_portal = 0
        while not self._done.is_set():
            if self._pause_probe.is_set():
                self._done.wait(0.25)
                continue
            try:
                if self._professional and time.monotonic() >= next_portal:
                    next_portal = time.monotonic() + 7
                    status = self._channel.call("pro-salud")
                    with self._lock:
                        for name in ("zabbix", "wazuh"):
                            self._view["interfaces"][name] = bool(
                                status.get(name) and name in self._bridges
                            )
                with self._lock:
                    sample = metrics(
                        self._view["contexto"], self._view["recibidos"], self._view["perdidos"]
                    )
                result = self._channel.call("sondeo", metrics=sample, timeout=5)
                if result.get("sonda"):
                    with self._lock:
                        self._view.update(result, activo=True)
                        if "diagnostico" not in result:
                            self._view.pop("diagnostico", None)
            except (RuntimeError, OSError):
                with self._lock:
                    self._view.update(activo=False, servicio=False, sonda=None)
            self._done.wait(0.53)

    def _refresh_id(self):
        if self._auth is None:
            return {}
        actual = self._auth.state()
        with self._audit_lock:
            for field, event in (
                ("logout_audit", "SESION_REVOCADA"),
                ("update_audit", "CUENTA_ACTUALIZADA"),
            ):
                if actual[field] and event not in self._seen:
                    self._channel.call("aviso", event=event)
                    self._seen.add(event)
            with self._lock:
                self._view["identidad"] = actual
        return actual

    def _audit(self):
        cursor = 0
        while not self._done.is_set():
            try:
                self._refresh_id()
                with safe(self._auth.folder / "keycloak.log").open("rb") as fp:
                    fp.seek(cursor)
                    for line in fp:
                        if not line.endswith(b"\n"):
                            break
                        cursor = fp.tell()
                        if len(line) > 65536:
                            continue
                        entry = json.loads(line)
                        if entry.get("loggerName") != "org.keycloak.events":
                            continue
                        message = entry["message"]
                        if 'realmName="aula"' not in message:
                            continue
                        if message.startswith('type="LOGIN_ERROR"'):
                            self._channel.call("aviso", event="LOGIN_ERROR")
                        if (
                            message.startswith('type="UPDATE_TOTP"')
                            and f'userId="{self._auth.target}"' in message
                        ):
                            self._publish_factor(self._auth.projected())
                        if (
                            any(t in message for t in ("ROLE_MAPPING", "GROUP_MEMBERSHIP"))
                            and self._auth.admin_id in message
                        ):
                            self._channel.call("aviso", event="CAMBIO_PRIVILEGIOS")
            except (OSError, RuntimeError, KeyError, ValueError):
                with self._lock:
                    self._view["identidad"] = {}
            self._done.wait(4)

    def _publish_factor(self, event):
        # El investigador y el lector periódico pueden observar la misma alta.
        with self._audit_lock:
            if event["event_id"] not in self._seen:
                self._channel.call("identidad", event=event)
                self._seen.add(event["event_id"])

    def _alerts(self, rule):
        return next((r for r in self.estado()["wazuh"]["alerts"] if r["rule"] == rule), None)

    def _wait_service(self, up, barrier=0):
        def check():
            state = self.estado()
            z = state["zabbix"]
            if (
                state["activo"]
                and state["servicio"] == up
                and z["valid"]
                and z["value"] == int(up)
                and z["problem"] != up
                and z["measured"] > barrier
            ):
                return dict(z, at=z["measured"])
            return None

        return wait_for(check, "Zabbix y HTTP no coinciden.")

    def call(self, action, **data):
        """Adaptador interno de la terminal. No se publica en el servidor de misión."""
        if not self._op:
            raise PermissionError("Recepción sin terminal administrativa.")
        self._op.require()
        if self._professional and action == "recuperar":
            raise PermissionError("Usar la terminal Linux de ingenieria.")
        if action == "identidad":
            self._publish_factor(data["event"])
            return wait_for(lambda: self._alerts("110725"), "Alta del factor sin alerta.")
        if action == "fim":
            return wait_for(lambda: self._alerts(data["rule"]), "Falta alerta de integridad.", 50)
        if action in ("zabbix", "wazuh"):
            return self.estado()[action]
        return self._channel.call(action, **data)

    def preparar_wazuh(self, cancel=None):
        from .portal import Bridge

        if not self._professional or not self._cyber or self._done.is_set():
            raise PermissionError("Wazuh Dashboard requiere el perfil Cyber Range.")
        stop = time.monotonic() + 305
        while not self._done.is_set() and not (cancel and cancel.is_set()):
            status = self._channel.call("pro-wazuh")
            if status["error"]:
                return status
            if status["ready"]:
                if "wazuh" not in self._bridges:
                    self._bridges["wazuh"] = Bridge("wazuh", self._channel)
                with self._lock:
                    self._view["interfaces"]["wazuh"] = True
                return status
            if time.monotonic() > stop:
                return {**status, "error": "Tiempo de preparación agotado."}
            self._done.wait(1)
        raise RuntimeError("Se cerró la estación.")

    def abrir(self, nombre, sujeto, vigente):
        if nombre not in self._bridges or not self.estado()["interfaces"].get(nombre):
            raise PermissionError("Interfaz no disponible en esta instancia.")
        return self._bridges[nombre].issue(sujeto, vigente)

    def indisponibilidad(self):
        if not self._professional or not self._cyber or self._done.is_set():
            raise PermissionError("Requiere el entorno de Cyber Range.")
        return self._channel.call("pro-stop")

    def _require_cyber(self):
        if not self._professional or not self._cyber or self._done.is_set():
            raise PermissionError("No hay una estación de Cyber Range activa.")

    def identidad(self, action):
        self._require_cyber()
        if not self._auth:
            raise PermissionError("Sin proveedor de ejercicio.")
        return self._auth.escenario(action)

    def directorio(self, event):
        self._require_cyber()
        return self._channel.call("directorio", event=event)

    def fuente(self):
        self._require_cyber()
        return self._channel.call("pro-source")["fuente"]

    def confirmar_presentacion(self):
        limit = time.monotonic() + 6
        while True:
            current = self.pantalla("estado")
            if current["regla"] == "550" or time.monotonic() >= limit:
                return current
            time.sleep(0.18)

    def forense(self, actor, command, *, confirm=False, edit=None):
        """Sólo para acciones autenticadas por el puesto. El huésped revalida cada argv."""
        self._require_cyber()
        result = self._channel.call(
            "pro-forensics", actor=actor, command=command, confirm=confirm, edit=edit
        )
        if result.get("artifact"):
            self._preserved = deepcopy(result["artifact"])
        return result

    def pantalla(self, modo="estado", *, actor="asistida"):
        if (
            not self._professional
            or not self._cyber
            or self._done.is_set()
            or modo not in ("estado", "alterar", "documentar", "restaurar")
        ):
            raise PermissionError("Control FIM de presentación no disponible.")
        if modo == "restaurar":
            from .linux_forense import PRESERVE, RESTORE

            prior = self._channel.call("pro-screen", mode="estado")
            if self._preserved is None:
                self.forense(actor, PRESERVE, confirm=True)
            self.forense(actor, RESTORE, confirm=True)
        else:
            prior = self._channel.call("pro-screen", mode=modo)
        if modo == "estado":
            return dict(prior, preservada=deepcopy(self._preserved))

        def check():
            row = self._channel.call("pro-screen", mode="estado")
            return (
                row if row["regla"] == "550" and row["integra"] == (modo == "restaurar") else None
            )

        result = wait_for(check, "Falta el registro FIM de presentación.", 48)
        return dict(result, preservada=deepcopy(self._preserved))

    def _recover_test(self):
        commands = (
            "id",
            "cat /proc/self/status",
            "ip route",
            "ss -ltn",
            "ps -C nginx -o pid,user,stat,comm",
            "tail -n 12 /var/log/estacion.log",
            "diff -u /referencia/estacion.conf /etc/estacion.conf",
            "cp /referencia/estacion.conf /etc/estacion.conf",
            "nginx -t -c /etc/estacion.conf",
            "nginx -c /etc/estacion.conf",
            "curl -fsS --max-time 2 http://192.0.2.2:18120/ready",
        )
        rows = [self.call("pro-command", command=cmd) for cmd in commands]
        require(
            rows[6]["code"] == 1 and all(r["code"] == 0 for i, r in enumerate(rows) if i != 6),
            "Comandos de ingeniería.",
        )
        require(
            "65532" in rows[0]["output"]
            and "NoNewPrivs:\t1" in rows[1]["output"]
            and "CapEff:\t0000000000000000" in rows[1]["output"]
            and "default" not in rows[2]["output"]
            and "18120" not in rows[3]["output"]
            and "client_max_body_size" in rows[6]["output"]
            and rows[-1]["output"] == "SOCL-AULA",
            "Aislamiento, configuración o conectividad del servicio.",
        )
        denied = 0
        for cmd in (
            "cat /etc/shadow",
            "ls -l /mnt",
            "ls -l /var/ossec",
            "ls -l /run",
            "ls -l /dev",
            "ls -l /home",
        ):
            try:
                self.call("pro-command", command=cmd)
            except RuntimeError:
                denied += 1
        require(denied == 6, "Límites de administración.")
        return {
            "uid": 65532,
            "capabilities": 0,
            "no_new_privs": True,
            "denegaciones": denied,
            "herramientas": [s.split()[0] for s in commands],
            "http": True,
        }

    def _record(self, cases):
        item = {
            "schema": "socl.ground.v7",
            "run_id": self._dest.name,
            "validation": self._validation,
            "measured_at": stamp(),
            "cases": cases,
            "state": self.estado(),
        }
        with safe(self._dest / "resultado.json").open("x", encoding="utf-8") as file:
            json.dump(item, file, ensure_ascii=False, indent=2, allow_nan=False)
            file.flush()
            os.fsync(file.fileno())

    def terminal(self, ejercicio="libre"):
        if self._validation or not self._auth or self._used:
            raise PermissionError("Se necesita una sesión atendida nueva.")
        if ejercicio not in {"libre", "servicio", "integridad", "identidad", "red"}:
            raise ValueError("Ejercicio de aula desconocido.")
        self._used = True
        if self._professional and not self._cyber and ejercicio in {"identidad", "integridad"}:
            raise ValueError("El ejercicio requiere el perfil Cyber Range.")
        cases = interactive(
            self,
            self._auth,
            self._op,
            ejercicio,
            self._dest,
            integrada=True,
            profesional=self._professional,
        )
        report = {dict(D="C", E="D", F="FIM")[k]: v for k, v in cases.items()}
        self._record(report)
        return report

    def aceptar(self, paso):
        """Usa la instancia actual. El callback conserva el control sobre el reloj de misión."""
        if not self._validation or not self._auth or self._used:
            raise PermissionError("Se requiere una validación nueva.")
        self._used = True
        cases = {}

        def exercise_c():
            self._wait_service(True)
            before = self.estado()
            paso("sano")
            normal = self.estado()
            self.call("pro-stop" if self._professional else "detener")
            down = self._wait_service(False)
            state = self.call("estado")
            self.call("registros")
            event = (
                wait_for(lambda: self._alerts("110741"), "Wazuh sin cambio de disponibilidad.")
                if self._cyber
                else {"rule": None}
            )
            paso("caido")
            interruption = self.estado()
            native = None
            if self._professional:
                native = self._recover_test()
                up = self.call("estado")
            else:
                up = self.call("recuperar")
            healthy = self._wait_service(True, down["measured"])
            recovery = (
                wait_for(lambda: self._alerts("110742"), "Wazuh sin recuperación.")
                if self._cyber
                else {"rule": None}
            )
            paso("recuperado")
            final = self.estado()
            test = service(down, state, up, healthy)
            test["observed"].update(
                tm_healthy=normal["paquetes_tm"] - before["paquetes_tm"],
                tm_failed=interruption["fallos_tm"] - normal["fallos_tm"],
                tm_leaks=interruption["paquetes_tm"] - normal["paquetes_tm"],
                tm_recovered=final["paquetes_tm"] - interruption["paquetes_tm"],
                dashboard=healthy["dashboard"],
                widgets=healthy["widgets"],
                wazuh_down=event["rule"],
                wazuh_up=recovery["rule"],
            )
            if native:
                test["observed"]["linux"] = native
            obs = test["observed"]
            test["ok"] = (
                test["ok"]
                and obs["tm_leaks"] == 0
                and min(obs["tm_healthy"], obs["tm_failed"], obs["tm_recovered"]) > 0
            )
            require(test["ok"], "No se observó el corte de TM de 954 bytes en las tres fases.")
            cases["C"] = test

        admin, engineer = self._evidence["login"]
        identity = exercise_e(
            self,
            self._auth,
            self._op,
            admin,
            engineer,
            None,
            engineering=exercise_c,
            engineering_only=not self._cyber,
        )
        if not self._cyber:
            self._record(cases)
            return cases
        self._refresh_id()
        require(identity["ok"], "Revocación, bloqueo o auditoría no confirmados.")
        paso("revocado")
        identity["observed"]["wazuh_logout"] = wait_for(
            lambda: self._alerts("110747"), "Falta el cierre en Wazuh."
        )["rule"]
        cases["D"] = identity
        created = self.call("artefacto")
        add = self.call("fim", rule="554")
        isolated = self.call("aislar")
        custody = self.call("cuarentena")
        recovered = self.call("reconectar")
        remove = self.call("fim", rule="553")
        fim = endpoint(
            created,
            add,
            isolated,
            custody,
            recovered,
            remove,
            self._wait_service(True, recovered["changed"]),
        )
        require(fim["ok"], "Falta evidencia de integridad o recuperación.")
        cases["FIM"] = fim
        self._record(cases)
        return cases


@contextmanager
def estacion(copia="cierre-01", validacion=False, atendida=True, *, profesional=False, cyber=True):
    """La estación existe durante todo el turno. Sólo el modo atendido inicia Keycloak."""
    from .__main__ import init

    if validacion and not atendida:
        raise ValueError("La validación requiere identidad de ingeniería.")
    base = BASE8 if profesional else BASE7
    private(safe(base))
    dest = private(safe(base / secrets.token_hex(16)))
    if atendida and profesional and not validacion:
        from .identidad import automaticas

        credentials = automaticas()
    else:
        credentials = init(validacion) if atendida else None
    with ExitStack() as stack:
        channel = stack.enter_context(
            aula(copia, recepcion=True, profesional=profesional, cyber=cyber)
        )
        directory = None
        if credentials:
            tmp = stack.enter_context(tempfile.TemporaryDirectory(dir=base, prefix="sesion-"))
            directory = stack.enter_context(
                provider(Path(tmp), *credentials, profesional=profesional)
            )
        session = Estacion(channel, dest, validacion, directory)
        if profesional:
            from .portal import Bridge

            session._professional = True
            session._cyber = bool(cyber)
            session._view["interfaces"].update(
                profesional=True, cyber=bool(cyber), terminal=bool(directory)
            )
            available = channel.call("pro-salud")
            for name in ("zabbix", "wazuh"):
                if available.get(name):
                    gateway = Bridge(name, channel)
                    stack.callback(gateway.close)
                    session._bridges[name] = gateway
                    session._view["interfaces"][name] = True
        if validacion:
            session._evidence["login"] = (credentials[1], credentials[3])
        session._monitor.start()
        auditor = None
        try:
            session._wait_service(True)
            wait_for(
                lambda: session.estado()["zabbix"]["metricas"].get("enlace") == 1,
                "No se comprobaron las métricas del segmento.",
            )
            if directory and session._cyber:
                session._refresh_id()
                auditor = threading.Thread(
                    target=session._audit, daemon=True, name="auditoria-aula"
                )
                auditor.start()
            yield session
        finally:
            session._done.set()
            if "wazuh" in session._bridges:
                session._bridges["wazuh"].close()
            session._monitor.join(8)
            if auditor:
                auditor.join(12)
            session._evidence.clear()
