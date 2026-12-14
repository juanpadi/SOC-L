"""Comprobación del puesto, delegación local y laboratorio IAM opcional."""

import time
from pathlib import Path

from flask import g, jsonify, request, send_from_directory

from integraciones.directorio.puesto import ACCIONES, CONSULTAS, Puesto
from socl import oidc
from socl.avanzado.archivo import Forbidden, Invalid, check, wall
from socl.avanzado.reglas import ROLES

from . import alta
from .funciones import CAMBIOS, PUESTOS, Sesion

WEB = Path(__file__).with_name("web")


def mfa(account, *, reciente=False):
    """Usar sólo después de la comprobación OIDC del guardián de sesión.

    El realm local exige OTP en el flujo de usuario y contraseña. La antigüedad
    proviene del id_token verificado, no del último refresh ni del reloj de misión.
    """
    if isinstance(account, Sesion):
        if account.revoked:
            return False
        account = account.account
    when = getattr(account, "auth_time", None)
    return (
        isinstance(account, oidc.Federated)
        and account.provider.client in ("socl-campus", "socl-turno")
        and type(when) is int
        and 0 <= time.time() - when <= (300 if reciente else 3600)
    )


def lectura(roles, panel, profile):
    """El puente y las cuentas nativas permanecen restringidos a esta estación."""
    if profile not in ("Cyber Range", "Operations"):
        return None
    if panel not in ("wazuh", "zabbix") or (panel == "wazuh" and profile != "Cyber Range"):
        return None
    return next((role for role in roles if role in ROLES), None)


def comprobacion(roles, profile, interfaces, yamcs):
    items = {
        "Meridiano": "Consulta",
        "Open MCT": "Consulta",
        "Bitácora y expediente": "Consulta del ejercicio",
        "Yamcs": "Consulta" if yamcs else "Sin confirmación del servidor",
        "Emisión de mandos": "Control habilitado" if "controller" in roles else "Sin autorización",
        "Aprobación crítica": "Dirección independiente"
        if "director" in roles
        else "Sin autorización",
    }
    for name in ("Wazuh", "Zabbix"):
        if not lectura(roles, name.lower(), profile):
            items[name] = "Requiere Cyber Range"
        elif not interfaces.get(name.lower()):
            items[name] = "Panel sin confirmar"
        else:
            items[name] = "Consulta del ejercicio"
    return items


def registrar(portal, app, access, control):
    network = getattr(control, "network", None)
    ground = getattr(network, "ground", None)
    if portal.profile == "Cyber Range" and ground is not None:
        portal.directory = Puesto(ground)
    grants = getattr(access, "grants", None)

    @app.before_request
    def permisos_link():
        if isinstance(getattr(g, "account", None), Sesion):
            g.account.sid = g.session
            if g.account.revoked:
                if network is not None:
                    network.drop(g.session)
                return jsonify(error="Sesión revocada."), 401

    @app.get("/api/permisos/vista")
    @app.get("/api/permisos/directorio")
    def permisos_page():
        return send_from_directory(WEB, "permisos.html")

    @app.get("/api/permisos/permisos.js")
    @app.get("/api/permisos/permisos.css")
    def permisos_asset():
        return send_from_directory(WEB, request.path.rsplit("/", 1)[-1])

    def current():
        with control.lock:
            state = control.store.state
            return state["run"], state["course"], state["closed"]

    @app.get("/api/permisos")
    def permisos_details():
        run, course, closed = current()
        state = ground.estado() if ground else {}
        interfaces = state.get("interfaces", {})
        y = getattr(network, "y", {})
        admin = g.roles == ["security"]
        return jsonify(
            csrf=g.csrf,
            participant=g.actor,
            profile=portal.profile,
            run=run,
            roles=[ROLES[r] for r in g.roles],
            admin=admin,
            available=PUESTOS if admin and grants else {},
            pending=alta.pendiente(access) if admin and grants else None,
            account=bool(interfaces.get("terminal") and course.get("armed") and not closed),
            directory=portal.directory.status() if portal.directory else None,
            recent=mfa(g.account, reciente=True),
            access=comprobacion(
                g.roles, portal.profile, interfaces, y.get("run") == run and y.get("available")
            ),
        )

    def execute(area, options, read_only, handler):
        op = g.body.get("operation")
        if not isinstance(op, str) or op not in options:
            raise Forbidden("Acción fuera del catálogo.")
        if g.body.get("run") != current()[0]:
            raise Forbidden("El ámbito cambió. Volvé a abrir el puesto.")
        admin = area == "delegación" or op not in read_only
        if admin and g.roles != ["security"]:
            access.audit(g.actor, f"{area} · {op} · rol denegado")
            raise Forbidden("Se requiere Administración de seguridad.")
        if admin and not mfa(g.account, reciente=True):
            access.audit(g.actor, f"{area} · {op} · renovación necesaria")
            return jsonify(error="Confirmá el segundo factor para administrar.", renew=True), 403
        access.audit(g.actor, f"{area} · {op} · recibida")
        try:
            result = handler(op)
        except (Invalid, Forbidden):
            access.audit(g.actor, f"{area} · {op} · rechazada")
            raise
        except (OSError, ValueError, RuntimeError, KeyError) as exc:
            access.audit(g.actor, f"{area} · {op} · sin confirmar · {type(exc).__name__}")
            return jsonify(error="Acción sin confirmar. Actualizá el estado antes de repetir."), 503
        access.audit(g.actor, f"{area} · {op} · confirmada")
        return jsonify(operation=op, actor=g.actor, at=wall(), run=g.body["run"], result=result)

    @app.post("/api/permisos")
    def permisos_assign():
        def change(op):
            check(grants is not None, "La delegación requiere el Campus federado.")
            if op == "consultar":
                return grants.describe(g.actor, g.body.get("target"))
            return grants.change(g.actor, g.body, network)

        return execute("delegación", CAMBIOS | {"consultar"}, set(), change)

    @app.post("/api/permisos/aula")
    def permisos_classroom():
        def action(op):
            _, course, closed = current()
            check(
                portal.profile == "Cyber Range"
                and course["spec"]["code"] == "CYB-03"
                and course["armed"]
                and not closed,
                "No hay una cuenta de práctica activa en este ámbito.",
            )
            return ground.identidad(op)

        return execute(
            "cuenta de ejercicio", {"estado", "revocar", "suspender"}, {"estado"}, action
        )

    @app.post("/api/permisos/autorizar")
    def permisos_authorize():
        def approval(op):
            check(grants is not None, "Se requiere el perfil Campus.")
            return alta.autorizar(access, g.account, g.body)

        return execute("autorización local", {"autorizar"}, set(), approval)

    @app.post("/api/permisos/directorio")
    def permisos_enterprise():
        def invoke(op):
            check(portal.directory is not None, "El módulo opcional requiere Cyber Range.")
            if op == "iniciar":
                check(not current()[2], "La práctica está cerrada.")
                return portal.directory.start()
            if op == "cerrar":
                return portal.directory.close()
            check(not current()[2] or op in CONSULTAS, "La práctica está cerrada.")
            return portal.directory.run(op)

        return execute("directorio", ACCIONES | {"iniciar", "cerrar"}, CONSULTAS, invoke)
