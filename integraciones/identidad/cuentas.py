"""Altas personales, rescate y baja desde la estación de administración de confianza."""

import json
import secrets
import sqlite3
import sys
from contextlib import closing
from getpass import getpass

from argon2.exceptions import VerificationError

from socl.__main__ import exclusive, location, require_saved
from socl.archive import Archive
from socl.oidc import reservation
from socl.web import ACCOUNT, PASSWORD

from . import admin, safe

SHIFT = "socl-turno"


def _personal(name):
    if (
        not ACCOUNT.fullmatch(name)
        or name.startswith(("service-account-", "ensayo-", "rescate-"))
        or name in ("operador", "observador")
    ):
        raise ValueError(
            "Elegí un usuario personal. Los nombres de servicio y ensayo están reservados."
        )


def _groups(groups):
    if set(groups) == {SHIFT}:
        return [SHIFT]
    if (
        not groups
        or not set(groups) <= set(admin.GROUPS)
        or {"socl-operador", "socl-observador"} <= set(groups)
    ):
        raise ValueError("Revisá los grupos. Sólo se admite un rol de misión.")
    return sorted(set(groups))


def _check_local(name, *, include_primary):
    # Sólo se pregunta por colisiones. No hay apertura como Mission, no se
    # tratan estas filas como autorización, ni se leen los verificadores.
    paths = [location("escenarios", d.name) for d in location("escenarios").glob("*") if d.is_dir()]
    if include_primary:
        paths.append(location("mission"))
    for directory in paths:
        db = directory / "mission.sqlite"
        if db.is_file():
            with closing(sqlite3.connect(db.as_uri() + "?mode=ro", uri=True)) as conn:
                if conn.execute("SELECT 1 FROM accounts WHERE name=?", (name,)).fetchone():
                    raise ValueError(
                        "Nombre en uso local. Elegí otro o resolvé primero el homónimo."
                    )


def invite(archive, name, extra=()):
    """Preparar una identidad deshabilitada, sin exportar el verificador de contraseña."""
    _personal(name)
    record = archive.account(name)
    if not record or not set(extra) <= set(admin.GROUPS[2:]):
        raise ValueError("Revisá la cuenta de origen y los permisos de consulta.")
    groups = _groups(["socl-" + record[0], *extra])
    marker = reservation(name)
    pending = safe(marker.with_suffix(".pendiente"))
    if marker.exists() or pending.exists() or admin.find(name):
        raise ValueError("Usuario registrado o pendiente de activación.")
    admin.request(
        "POST",
        "/users",
        dict(
            username=name,
            firstName=name,
            lastName="SOCL",
            email=name + "@socl.invalid",
            enabled=False,
            requiredActions=["CONFIGURE_TOTP"],
            groups=["/" + g for g in groups],
        ),
    )
    with pending.open("x", encoding="utf8") as f:
        json.dump({"id": admin.find(name)["id"], "role": record[0]}, f)


def activate(archive, name):
    _personal(name)
    marker = reservation(name)
    pending = safe(marker.with_suffix(".pendiente"))
    if not pending.exists() or marker.exists():
        raise ValueError("No hay una invitación pendiente para esa cuenta.")
    invite_data = json.loads(pending.read_bytes())
    user = admin.find(name)
    record = archive.account(name)
    if (
        not user
        or user["id"] != invite_data["id"]
        or user["enabled"]
        or not record
        or record[0] != invite_data["role"]
    ):
        raise ValueError("Revisá la identidad y los permisos antes de activar.")
    path = "/users/" + user["id"]
    groups = [g["name"] for g in admin.request("GET", path + "/groups")]
    if "socl-" + record[0] not in _groups(groups):
        raise ValueError("El rol de origen cambió.")
    old = getpass("Contraseña actual de la misión principal (sólo se valida en SOCL): ")
    try:
        PASSWORD.verify(record[1], old)
    except VerificationError:
        with archive.transaction() as state:
            archive.event(state, "ACCESO FALLIDO", "Activación rechazada", name, "warn")
        raise ValueError("No se verificó la cuenta local.") from None
    new = getpass("Contraseña nueva y exclusiva para Keycloak (14 a 256 caracteres): ")
    if not 14 <= len(new) <= 256 or old == new or new != getpass("Repetí la nueva contraseña: "):
        raise ValueError("Se requiere una contraseña distinta, válida y confirmada.")
    if record[0] == "operador":
        others = archive.db.execute(
            "SELECT name FROM accounts WHERE role='operador' AND name<>?", (name,)
        )
        if not any(not reservation(other).exists() for (other,) in others):
            rescue = "rescate-" + secrets.token_hex(4)
            password = secrets.token_urlsafe(24)
            print("Guardá este acceso de emergencia independiente de la misión principal.")
            print("Usuario", rescue, "\nContraseña", password)
            if input("¿Lo guardaste en un lugar seguro? [s/N] ").strip().lower() != "s":
                raise ValueError("Activación cancelada.")
            archive.set_account(rescue, "operador", PASSWORD.hash(password))
    admin.request(
        "PUT", path + "/reset-password", {"type": "password", "value": new, "temporary": False}
    )
    # Reservar el nombre incluso al recuperar una copia vieja de la misión.
    pending.rename(marker)
    try:
        admin.request("PUT", path, {"enabled": True, "requiredActions": ["CONFIGURE_TOTP"]})
    except admin.AdminError:
        marker.rename(pending)
        raise
    with archive.transaction() as state:
        archive.event(state, "CUENTA", "Vinculación con Keycloak", name)
    print("Ingresá con Keycloak en http://127.0.0.1:8765/ y configurá tu autenticador TOTP ahora.")


def revoke(uid):
    path = "/users/" + uid
    try:
        admin.request("POST", path + "/logout")
    except TimeoutError:
        pass
    if admin.request("GET", path + "/sessions"):
        raise RuntimeError("Keycloak aún informa sesiones de usuario.")
    print("Sin sesiones en Keycloak. Verificá también las sesiones propias de Wazuh y Zabbix.")


def shift_group():
    matches = [g for g in admin.request("GET", "/groups") if g["path"] == "/" + SHIFT]
    if len(matches) != 1:
        raise ValueError("Configurá primero el cliente de turno.")
    return matches[0]["id"]


def link_shift(uid, group):
    """Completar el alta de una cuenta nueva sin acceso a la misión anterior."""
    path = "/users/" + uid + "/groups"
    if admin.request("GET", path):
        raise ValueError("La cuenta ya tiene permisos. Revisá la asignación.")
    admin.request("PUT", path + "/" + group)
    if [g["path"] for g in admin.request("GET", path)] != ["/" + SHIFT]:
        raise ValueError("No se confirmó la asignación al turno.")


def manage(action, name):
    _personal(name)
    if action == "activar" or action == "invitar":
        directory = location("mission")
        require_saved(directory)
        with exclusive(directory), closing(Archive(directory)) as archive:
            if action == "activar":
                activate(archive, name)
            else:
                print("Grupos de consulta opcionales", *admin.GROUPS[2:])
                _check_local(name, include_primary=False)
                invite(archive, name, input("Separados por espacios: ").split())
                print("Cuenta pendiente. Ejecutá Centro.cmd activar identidad.")
        return
    user = admin.find(name)
    if action == "alta":
        print("Grupos disponibles", *admin.GROUPS, "o exclusivamente", SHIFT)
        groups = _groups(input("Grupos separados por espacios: ").split())
        if user or reservation(name).exists():
            raise ValueError("Ese usuario ya existe.")
        _check_local(name, include_primary=True)
        temporary = secrets.token_urlsafe(24)
        shift = shift_group() if groups == [SHIFT] else None
        uid = admin.create(name, [] if shift else groups, temporary, temporary=True)
        with reservation(name).open("x", encoding="ascii") as marker:
            json.dump({"id": uid}, marker)
        if shift:
            link_shift(uid, shift)
        print("Contraseña temporal de primer ingreso", temporary)
        return
    if not user or not reservation(name).exists():
        raise ValueError("No hay una cuenta gestionada activa o suspendida.")
    uid = user["id"]
    if json.loads(reservation(name).read_bytes())["id"] != uid:
        raise ValueError("El identificador de Keycloak cambió.")
    path = "/users/" + uid
    if action == "ver":
        print(
            "Habilitada",
            user["enabled"],
            "Grupos",
            [g["name"] for g in admin.request("GET", path + "/groups")],
            "Sesiones",
            len(admin.request("GET", path + "/sessions")),
        )
        return
    if action not in ("suspender", "habilitar", "revocar", "permisos"):
        raise ValueError("Opción desconocida.")
    if input(f"¿Confirmás {action} para {name}? [s/N] ").strip().lower() != "s":
        raise ValueError("Cancelado.")
    if action == "permisos":
        print("Grupos disponibles", *admin.GROUPS, "o exclusivamente", SHIFT)
        target = set(_groups(input("Nueva selección completa separada por espacios: ").split()))
        known = {
            g["name"]: g["id"]
            for g in admin.request("GET", "/groups")
            if g["name"] in (*admin.GROUPS, SHIFT)
        }
        if not target <= known.keys():
            raise ValueError("Falta un grupo en el proveedor. Revisá la configuración.")
        current = {g["name"] for g in admin.request("GET", path + "/groups")} & set(known)
        admin.request("PUT", path, {"enabled": False})
        revoke(uid)
        for group in current - target:
            admin.request("DELETE", path + "/groups/" + known[group])
        for group in target - current:
            admin.request("PUT", path + "/groups/" + known[group])
        admin.request("PUT", path, {"enabled": user["enabled"]})
        return
    if action in ("suspender", "habilitar"):
        admin.request("PUT", path, {"enabled": action == "habilitar"})
    if action != "habilitar":
        revoke(uid)


def interactive(activation):
    if not sys.stdin.isatty() or not sys.stdout.isatty():
        raise ValueError("Usá una terminal privada interactiva.")
    action = (
        "activar"
        if activation
        else input("Acción (ver, invitar, alta, permisos, revocar, suspender, habilitar): ").strip()
    )
    manage(action, input("Usuario personal: ").strip())
