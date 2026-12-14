"""Cliente adicional del ámbito local. Ningún usuario ni cliente existente se edita."""

import hashlib
import json
import secrets
import threading
from datetime import UTC, datetime

from integraciones.continuidad.custodia import private, protect, recover
from integraciones.identidad import admin
from socl import oidc

from .archivo import BASE, canon, check, secure
from .reglas import ROLES

PORT = 8766
HOST = "127.0.0.7"
ORIGIN = f"http://{HOST}:{PORT}"
CLIENT = "socl-turno"
CALLBACK = ORIGIN + "/auth/callback"


def subject(uid):
    return "u-" + hashlib.sha256(("socl.turno." + uid).encode()).hexdigest()[:20]


class Access:
    def __init__(self, folder=BASE, *, campus=False):
        self.client = "socl-campus" if campus else CLIENT
        self.callback = "http://127.0.0.15:8768/auth/callback" if campus else CALLBACK
        self.folder = private(folder)
        self.lock = threading.Lock()
        if campus:
            from socl.campus.funciones import Delegaciones

            self.grants = Delegaciones(self)

    def audit(self, who, event):
        with self.lock, secure(self.folder / "accesos.jsonl").open("ab") as log:
            log.write(
                canon(dict(at=datetime.now(UTC).isoformat(), subject=who, event=event)) + b"\n"
            )

    def _group(self):
        from integraciones.identidad.cuentas import SHIFT, shift_group

        if not any(g["path"] == "/" + SHIFT for g in admin.request("GET", "/groups")):
            admin.request("POST", "/groups", {"name": SHIFT})
            self.audit("local", "Alta de grupo exclusivo " + SHIFT)
        shift_group()

    def configure(self):
        path = secure(self.folder / "cliente.dpapi")
        found = admin.request("GET", "/clients?clientId=" + self.client)
        check(len(found) <= 1, "Identidad ambigua de cliente.")
        if found:
            cfg = found[0]
            check(
                path.exists()
                and cfg["enabled"]
                and cfg.get("redirectUris") == [self.callback]
                and not any(
                    cfg.get(k)
                    for k in (
                        "serviceAccountsEnabled",
                        "implicitFlowEnabled",
                        "directAccessGrantsEnabled",
                        "publicClient",
                    )
                )
                and cfg.get("attributes", {}).get("pkce.code.challenge.method") == "S256",
                "Cliente preexistente incompatible. No se modificó.",
            )
            self._group()
            return
        if not path.exists():
            with path.open("xb") as f:
                f.write(protect(secrets.token_urlsafe(36).encode(), b"socl.turno.oidc.v1"))
        key = self.key()
        group = dict(
            name="funciones",
            protocol="openid-connect",
            protocolMapper="oidc-group-membership-mapper",
            config={
                "claim.name": "groups",
                "full.path": "false",
                "access.token.claim": "true",
                "id.token.claim": "true",
                "introspection.token.claim": "true",
            },
        )
        cfg = dict(
            clientId=self.client,
            name="SOC-L · Turno avanzado",
            protocol="openid-connect",
            publicClient=False,
            secret=key,
            standardFlowEnabled=True,
            directAccessGrantsEnabled=False,
            implicitFlowEnabled=False,
            serviceAccountsEnabled=False,
            fullScopeAllowed=False,
            redirectUris=[self.callback],
            attributes={"pkce.code.challenge.method": "S256"},
            protocolMappers=[
                group,
                dict(
                    name="audiencia-turno",
                    protocol="openid-connect",
                    protocolMapper="oidc-audience-mapper",
                    config={
                        "included.client.audience": self.client,
                        "access.token.claim": "true",
                        "introspection.token.claim": "true",
                        "id.token.claim": "false",
                    },
                ),
            ],
        )
        admin.request("POST", "/clients", cfg)
        self.audit("local", "Alta de cliente " + self.client)
        check(
            len(admin.request("GET", "/clients?clientId=" + self.client)) == 1,
            "No se confirmó el alta.",
        )

        self._group()

    def key(self):
        return recover(
            secure(self.folder / "cliente.dpapi").read_bytes(), b"socl.turno.oidc.v1"
        ).decode()

    def provider(self):
        if self.client == "socl-campus":
            from socl.campus.funciones import CampusProvider

            return CampusProvider(self)
        return oidc.Provider(self.key(), client=self.client, callback=self.callback)

    def campus_roles(self, uid, role, base):
        # Los participantes creados para el Campus no reciben un puesto del Turno anterior.
        if role == "turno" and secure(self.folder / (subject(uid) + ".dpapi")).exists():
            actor, roles = Access.resolve(self, uid, role)
        else:
            actor, roles = base.resolve(uid, role)
        return actor, self.grants.resolve(actor, role, roles)

    def assign(self, uid, roles, *, scope="operador"):
        check(scope in ("operador", "turno"), "Grupo de alta inválido.")
        check(
            roles and len(set(roles)) == len(roles) and set(roles) <= set(ROLES),
            "Funciones inválidas.",
        )
        check(
            len(roles) == 1 or not set(roles) & {"director", "security", "instructor", "observer"},
            "La dirección, seguridad, observación e instrucción se asignan por separado.",
        )
        actor = subject(uid)
        path = secure(self.folder / (actor + ".dpapi"))
        tmp = secure(self.folder / (actor + "-" + secrets.token_hex(6) + ".tmp"))
        with tmp.open("xb") as f:
            f.write(protect(canon(dict(scope=scope, roles=roles)), actor.encode()))
        tmp.replace(path)
        self.audit(actor, "Asignación local · " + ", ".join(roles))

    def resolve(self, uid, role):
        actor = subject(uid)
        if role == "observador":
            return actor, ["observer"]
        check(role in ("operador", "turno"), "Falta acceso al laboratorio.")
        path = secure(self.folder / (actor + ".dpapi"))
        if path.exists():
            grant = json.loads(recover(path.read_bytes(), actor.encode()))
            check(
                isinstance(grant, dict) and grant.get("scope") == role,
                "Reasigná las funciones tras cambiar el grupo.",
            )
            roles = grant["roles"]
        else:
            check(role == "operador", "Falta la asignación específica del puesto.")
            roles = ["controller", "planner", "station", "engineer"]
        check(roles and set(roles) <= set(ROLES), "Funciones desconocidas.")
        return actor, roles
