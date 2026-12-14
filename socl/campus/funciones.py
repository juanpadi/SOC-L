"""Delegación del Campus. Ninguna ruta web usa la API del realm persistente."""

import json
import re
import secrets
import threading
import time
import weakref

from integraciones.continuidad.custodia import protect, recover
from socl import oidc
from socl.avanzado.acceso import subject
from socl.avanzado.archivo import Forbidden, canon, check, secure
from socl.avanzado.reglas import ROLES

SEPARADOS = {"security", "director", "instructor"}
PUESTOS = {r: name for r, name in ROLES.items() if r not in SEPARADOS}
CAMBIOS = {"asignar", "revocar", "suspender", "habilitar"}


class CampusProvider(oidc.Provider):
    def __init__(self, access):
        self.grants = access.grants
        super().__init__(access.key(), client=access.client, callback=access.callback)

    def finish(self, args, cookie):
        name, account = super().finish(args, cookie)
        return name, Sesion(account, self.grants)


class Sesion:
    """La comprobación se usa en Hub, paneles nativos y autorización de TC."""

    def __init__(self, account, grants):
        self.account = account
        self.sub, self.role = account.sub, account.role
        self.auth_time = account.auth_time
        self.revoked = False
        self.sid = None
        grants.attach(self)

    def check(self):
        if self.revoked:
            raise oidc.Invalid()
        self.account.check()
        if self.revoked:
            raise oidc.Invalid()

    def logout(self):
        self.revoked = True
        self.account.logout()


class Delegaciones:
    """El documento se vincula al titular, ámbito y asignación base.

    No se enumeran cuentas de Keycloak. Los participantes comunican su código
    de puesto a Seguridad por un canal de confianza. Los tokens sólo viven
    en la sesión existente, nunca en el registro administrativo.
    """

    def __init__(self, access):
        self.access = access
        self.sessions = weakref.WeakSet()
        self.members = {}
        self.lock = threading.RLock()

    def path(self, actor):
        check(
            isinstance(actor, str) and re.fullmatch("u-[0-9a-f]{20}", actor),
            "Código de participante inválido.",
        )
        return secure(self.access.folder / (actor + ".campus"))

    def read(self, actor):
        path = self.path(actor)
        if not path.exists():
            return {}
        grant = json.loads(recover(path.read_bytes(), ("campus/" + actor).encode()))
        check(
            type(grant) is dict
            and grant.get("scope") in ("turno", "operador", "observador")
            and type(grant.get("disabled")) is bool
            and type(grant.get("after")) is int
            and type(grant.get("roles")) is list
            and grant["roles"]
            and set(grant["roles"]) <= PUESTOS.keys(),
            "Revisá la asignación privada del Campus.",
        )
        return grant

    def save(self, actor, grant):
        path = self.path(actor)
        temp = secure(path.with_name(secrets.token_hex(16) + ".tmp"))
        try:
            with temp.open("xb") as out:
                out.write(protect(canon(grant), ("campus/" + actor).encode()))
            temp.replace(path)
        finally:
            temp.unlink(missing_ok=True)

    def attach(self, account):
        actor = subject(account.sub)
        with self.lock:
            grant = self.read(actor)
            if grant and (
                grant["disabled"]
                or type(account.auth_time) is not int
                or account.auth_time <= grant["after"]
            ):
                raise oidc.Denied()
            self.sessions.add(account)

    def resolve(self, actor, scope, base):
        with self.lock:
            self.members[actor] = (scope, tuple(base))
            grant = self.read(actor)
            if not grant:
                return base
            check(
                not grant["disabled"]
                and grant["scope"] == scope
                and grant.get("base") == sorted(base)
                and not set(base) & SEPARADOS
                and (scope != "observador" or grant["roles"] == ["observer"]),
                "Revisá la habilitación y la asignación de base.",
            )
            return grant["roles"]

    def describe(self, actor, target):
        self.path(target)
        if actor == target:
            raise Forbidden("La asignación propia requiere otra identidad.")
        with self.lock:
            record = self.read(target)
            scope, base = self.members.get(target) or (record.get("scope"), record.get("base"))
            check(base, "Pedile al participante que ingrese primero al Campus.")
            if set(base) & SEPARADOS:
                raise Forbidden("Puesto reservado al alta independiente.")
            check(
                not record or (scope == record["scope"] and sorted(base) == record["base"]),
                "Cambió la asignación base. Requiere revisión fuera del Campus.",
            )
            return dict(
                target=target,
                scope=scope,
                roles=record.get("roles", list(base)),
                disabled=record.get("disabled", False),
                revision=record.get("revision", "inicial"),
            )

    def change(self, actor, data, network):
        operation = data.get("operation")
        target = data.get("target")
        check(isinstance(operation, str) and operation in CAMBIOS, "Acción no habilitada.")
        with self.lock:
            before = self.describe(actor, target)
            check(
                data.get("revision") == before["revision"],
                "El permiso cambió. Volvé a consultar antes de confirmar.",
            )
            base = self.members[target][1] if target in self.members else self.read(target)["base"]
            roles = before["roles"]
            if operation == "asignar":
                roles = data.get("roles")
                check(
                    isinstance(roles, list)
                    and roles
                    and all(isinstance(r, str) and r in PUESTOS for r in roles)
                    and len(roles) == len(set(roles))
                    and (len(roles) == 1 or "observer" not in roles)
                    and before["scope"] != "observador"
                    and not before["disabled"],
                    "Asignación fuera de ámbito. Observación es exclusiva.",
                )
            elif operation in ("habilitar", "suspender"):
                check(before["disabled"] == (operation == "habilitar"), "Estado ya registrado.")
            record = dict(
                scope=before["scope"],
                base=sorted(base),
                roles=roles,
                disabled=operation == "suspender"
                or (operation == "revocar" and before["disabled"]),
                after=int(time.time()),
                revision=secrets.token_hex(12),
            )
            self.save(target, record)
            stale = [s for s in self.sessions if subject(s.sub) == target]
            for account in stale:
                account.revoked = True
            after = self.describe(actor, target)
            self.access.audit(
                actor,
                f"Campus · {operation} · {target} · {before['roles']} → {roles} · {record['revision']}",
            )
        # No retener el bloqueo durante el cierre de otras herramientas.
        for account in stale:
            if network is not None and account.sid:
                network.drop(account.sid)
        return dict(before=before, after=after, revoked=len(stale))
