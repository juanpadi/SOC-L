"""Keycloak de aula nuevo en la unidad del proyecto. No usa cuentas, llaves ni datos del proveedor activo."""

import hmac
import http.client
import json
import os
import re
import secrets
import shutil
import socket
import subprocess
import threading
import time
from contextlib import closing, contextmanager
from datetime import UTC, datetime
from pathlib import Path
from urllib.parse import urlencode

from integraciones import identidad as kc
from integraciones.continuidad.custodia import private
from scripts.requisitos import checked_node

from .entorno import safe

IP = "127.0.0.6"
PRO = "127.0.0.12"
URL = "http://" + IP + ":18086"
AUTH = URL + "/realms/aula"
CONSOLE = URL + "/admin/aula/console/"
ADMIN = "/admin/realms/aula"
OPERATOR = "prueba-estacion"
ADMIN_ROLES = (
    "manage-users",
    "query-groups",
    "query-users",
    "view-events",
    "view-realm",
    "view-clients",
)
REDIRECT = "http://127.0.0.6:18087/retorno"


def automaticas():
    """Única identidad humana sintética. Sin administradores interactivos auxiliares."""
    return (None, None, None, None, secrets.token_urlsafe(32), True)


def request(method, path, doc=None, *, token=None, form=False, port=18086, ip=IP):
    if ip not in (IP, PRO):
        raise ValueError("Origen de identidad no permitido.")
    headers = {"Accept": "application/json"}
    if token:
        headers["Authorization"] = "Bearer " + token
    body = None
    if doc is not None:
        if form:
            headers["Content-Type"] = "application/x-www-form-urlencoded"
            body = urlencode(doc)
        else:
            headers["Content-Type"] = "application/json"
            body = json.dumps(doc)
    with closing(http.client.HTTPConnection(ip, port, timeout=10)) as conn:
        conn.request(method, path, body, headers)
        resp = conn.getresponse()
        raw = resp.read()
        if not 200 <= resp.status < 300:
            raise RuntimeError(f"Keycloak del aula rechazó {method} ({resp.status}).")
        return json.loads(raw) if raw else None


class Directory:
    def __init__(
        self,
        folder,
        client_pass,
        admin,
        admin_pass,
        engineer,
        engineer_pass,
        operator_password,
        ip=IP,
        automatico=False,
    ):
        self.ip = ip
        self.folder = folder
        self.admin = admin
        self.engineer = engineer
        self.salt = secrets.token_bytes(32)
        token = request(
            "POST",
            "/realms/master/protocol/openid-connect/token",
            {
                "grant_type": "client_credentials",
                "client_id": "alta-aula",
                "client_secret": client_pass,
            },
            form=True,
            ip=self.ip,
        )["access_token"]

        def master(method, path, doc=None):
            return request(method, "/admin/realms" + path, doc, token=token, ip=self.ip)

        def realm(method, path, doc=None):
            return master(method, "/aula" + path, doc)

        master(
            "POST",
            "",
            dict(
                realm="aula",
                enabled=True,
                sslRequired="external",
                registrationAllowed=False,
                rememberMe=False,
                loginWithEmailAllowed=False,
                passwordPolicy="length(14) and notUsername",
                bruteForceProtected=True,
                accessTokenLifespan=180,
                ssoSessionIdleTimeout=900,
                ssoSessionMaxLifespan=3600,
                eventsEnabled=True,
                eventsExpiration=86400,
                eventsListeners=["jboss-logging"],
                adminEventsEnabled=True,
                adminEventsDetailsEnabled=False,
            ),
        )
        realm("POST", "/authentication/flows/browser/copy", {"newName": "aula-mfa"})
        executions = "/authentication/flows/aula-mfa/executions"
        flows = realm("GET", executions)
        otp = next(i for i, f in enumerate(flows) if f.get("providerId") == "auth-otp-form")
        section = next(i for i in reversed(range(otp)) if flows[i]["level"] == 1)
        for i in [otp, section, *range(section + 1, otp)]:
            mode = "REQUIRED" if i in (section, otp) else "DISABLED"
            if mode == "DISABLED" and flows[i].get("providerId") not in (
                "conditional-user-configured",
                "conditional-credential",
            ):
                raise RuntimeError("Revisar flujo de autenticación.")
            if flows[i].get("requirement") != mode:
                realm("PUT", executions, {**flows[i], "requirement": mode})
        realm("PUT", "", {"browserFlow": "aula-mfa"})
        for group in ["ingenieria-tierra", "operacion", "seguridad"]:
            realm("POST", "/groups", {"name": group})
        mgmt = realm("GET", "/clients?clientId=realm-management")[0]["id"]

        def roles(uid, names):
            grants = [realm("GET", f"/clients/{mgmt}/roles/" + r) for r in names]
            realm("POST", f"/users/{uid}/role-mappings/clients/{mgmt}", grants)

        def user(name, password, group):
            realm(
                "POST",
                "/users",
                dict(
                    username=name,
                    firstName="Aula",
                    lastName=name,
                    email=name + "@aula.invalid",
                    emailVerified=True,
                    enabled=True,
                    groups=["/" + group],
                    credentials=[dict(type="password", value=password, temporary=False)],
                ),
            )
            return realm("GET", "/users?exact=true&username=" + name)[0]["id"]

        self.mutacion = threading.Lock()
        self.manager = None
        if not automatico:
            self.admin_id = user(admin, admin_pass, "seguridad")
            roles(self.admin_id, ADMIN_ROLES)
            self.engineer_id = user(engineer, engineer_pass, "ingenieria-tierra")
        self.test_password = operator_password or secrets.token_urlsafe(24)
        self.target = user(OPERATOR, self.test_password, "operacion")
        self.client_pass = secrets.token_urlsafe(36)
        realm(
            "POST",
            "/clients",
            dict(
                clientId="consulta-aula",
                protocol="openid-connect",
                secret=self.client_pass,
                serviceAccountsEnabled=True,
                publicClient=False,
                directAccessGrantsEnabled=False,
                standardFlowEnabled=False,
                implicitFlowEnabled=False,
            ),
        )
        cid = realm("GET", "/clients?clientId=consulta-aula")[0]["id"]
        scope = next(x["id"] for x in realm("GET", "/client-scopes") if x["name"] == "kc-admin-api")
        realm("PUT", f"/clients/{cid}/default-client-scopes/{scope}")
        sid = realm("GET", f"/clients/{cid}/service-account-user")["id"]
        roles(sid, ("view-users", "view-events", "query-users"))
        if automatico:
            if ip != PRO:
                raise ValueError("Alta de escenario fuera del segmento de prácticas.")
            self.manager = secrets.token_urlsafe(36)
            realm(
                "POST",
                "/clients",
                dict(
                    clientId="contencion-aula",
                    protocol="openid-connect",
                    secret=self.manager,
                    serviceAccountsEnabled=True,
                    publicClient=False,
                    directAccessGrantsEnabled=False,
                    standardFlowEnabled=False,
                    implicitFlowEnabled=False,
                ),
            )
            mid = realm("GET", "/clients?clientId=contencion-aula")[0]["id"]
            realm("PUT", f"/clients/{mid}/default-client-scopes/{scope}")
            self.admin_id = realm("GET", f"/clients/{mid}/service-account-user")["id"]
            roles(self.admin_id, ("manage-users",))
        realm(
            "POST",
            "/clients",
            dict(
                clientId="terminal-aula",
                protocol="openid-connect",
                publicClient=True,
                standardFlowEnabled=True,
                directAccessGrantsEnabled=False,
                implicitFlowEnabled=False,
                redirectUris=[REDIRECT.replace(IP, self.ip)],
                attributes={"pkce.code.challenge.method": "S256"},
            ),
        )
        for app in realm("GET", "/clients?clientId=admin-cli"):
            realm("PUT", "/clients/" + app["id"], {"directAccessGrantsEnabled": False})
        root_id = master("GET", "/master/clients?clientId=alta-aula")[0]["id"]
        master("DELETE", "/master/clients/" + root_id)
        self.get("/users/count")
        if automatico:
            self._inicio()

    def _inicio(self):
        # Perfil efímero e independiente. El alta TOTP debe producir un evento nativo.
        temp = safe(self.folder / "tmp")
        env = kc._env()
        for key in ("TEMP", "TMP", "TMPDIR", "HOME", "USERPROFILE", "APPDATA", "LOCALAPPDATA"):
            env[key] = str(temp)
        if not os.environ.get("PLAYWRIGHT_BROWSERS_PATH"):
            env["PLAYWRIGHT_BROWSERS_PATH"] = str(kc.BASE.parent / "browsers")
        task = subprocess.run(
            [checked_node(), str(Path(__file__).with_name("validar.cjs")), "profesional"],
            cwd=self.folder,
            env=env,
            input=json.dumps({"onlyTarget": True, "op": self.test_password}).encode(),
            stdout=subprocess.PIPE,
            stderr=subprocess.DEVNULL,
            creationflags=subprocess.CREATE_NO_WINDOW,
            timeout=70,
        )
        self.test_password = None
        if (
            task.returncode
            or task.stdout.strip() != b'{"target":true}'
            or not self.state()["sessions"]
        ):
            raise RuntimeError("No se confirmó la sesión sintética en el proveedor de práctica.")

    def escenario(self, action):
        """Contención real con API del realm descartable y único objetivo fijo."""
        if not self.manager or self.ip != PRO or action not in ("estado", "revocar", "suspender"):
            raise PermissionError("La operación exige el ámbito de práctica de identidad.")
        with self.mutacion:
            before = self.state()
            if action == "estado":
                return before
            if (action == "suspender" and not before["enabled"]) or (
                action == "revocar" and before["logout_audit"] and not before["sessions"]
            ):
                raise ValueError("La medida ya se encuentra aplicada.")
            token = request(
                "POST",
                "/realms/aula/protocol/openid-connect/token",
                {
                    "grant_type": "client_credentials",
                    "client_id": "contencion-aula",
                    "client_secret": self.manager,
                },
                form=True,
                ip=PRO,
            )["access_token"]
            user = ADMIN + "/users/" + self.target
            if action == "revocar":
                request("POST", user + "/logout", token=token, ip=PRO)
            else:
                request("PUT", user, {"enabled": False}, token=token, ip=PRO)
            after = self.state()
            expected = (
                not after["sessions"] and after["logout_audit"]
                if action == "revocar"
                else not after["enabled"] and after["update_audit"]
            )
            if not expected:
                raise RuntimeError("Keycloak no confirmó la contención.")
            return dict(before=before, after=after)

    def get(self, path):
        token = request(
            "POST",
            "/realms/aula/protocol/openid-connect/token",
            {
                "grant_type": "client_credentials",
                "client_id": "consulta-aula",
                "client_secret": self.client_pass,
            },
            form=True,
            ip=self.ip,
        )["access_token"]
        return request("GET", ADMIN + path, token=token, ip=self.ip)

    def state(self):
        events = self.get("/admin-events?max=100")
        user = "/users/" + self.target
        own = [e for e in events if e.get("authDetails", {}).get("userId") == self.admin_id]
        return {
            "sessions": len(self.get(user + "/sessions")),
            "enabled": self.get(user)["enabled"],
            "logout_audit": any(
                e.get("resourcePath") == "users/" + self.target + "/logout" and not e.get("error")
                for e in own
            ),
            "update_audit": any(
                e.get("operationType") == "UPDATE"
                and e.get("resourcePath") == "users/" + self.target
                and not e.get("error")
                for e in own
            ),
        }

    def projected(self):
        # Sólo el alta de TOTP de la identidad sintética reservada para este ejercicio.
        with safe(self.folder / "keycloak.log").open("rb") as f:
            for line in f:
                if len(line) > 65536 or not line.endswith(b"\n"):
                    continue
                data = json.loads(line)
                if data.get("loggerName") != "org.keycloak.events":
                    continue
                msg = data["message"]
                if not re.match(
                    r'^type="?UPDATE_TOTP"?, .*?realmName="?aula"?, .*?userId="?'
                    + self.target
                    + r'"?(?:,|$)',
                    msg,
                ):
                    continue

                def tag(text):
                    return hmac.digest(self.salt, text, "sha256").hex()[:32]

                return dict(
                    idp_realm="aula",
                    idp_action="UPDATE_TOTP",
                    socl_stream="socl.keycloak.v1",
                    actor_ref=tag(b"actor/" + self.target.encode()),
                    event_id=tag(b"event/" + line),
                    observed_at=datetime.fromisoformat(data["timestamp"])
                    .astimezone(UTC)
                    .isoformat(timespec="milliseconds")
                    .replace("+00:00", "Z"),
                )
        raise RuntimeError("Keycloak de aula aún no registró un alta de segundo factor.")


@contextmanager
def provider(
    work,
    admin,
    admin_pass,
    engineer,
    engineer_pass,
    operator_password=None,
    automatico=False,
    *,
    profesional=False,
):
    ip = PRO if profesional else IP
    folder = private(safe(work / "idp"))
    home = folder / kc.KC.name
    for port in (18086, 19086, 18087):
        with socket.socket() as probe:
            probe.bind((ip, port))
    for name in ("conf", "lib", "providers", "themes"):
        shutil.copytree(kc.safe(kc.KC / name), home / name)
    (folder / "tmp").mkdir()
    (folder / "classes").mkdir()
    shutil.copyfile(
        kc.safe(kc.BASE / "classes/Proveedor.class"), folder / "classes/Proveedor.class"
    )
    if (home / "data").exists():
        raise RuntimeError("No se permite reutilizar un proveedor anterior.")
    args = kc._java()
    args = [args[0], *(s.replace(str(kc.BASE), str(folder)) for s in args[1:])]
    args.extend(
        [
            "Proveedor",
            "start",
            "--optimized",
            "--cache=local",
            "--http-enabled=true",
            "--hostname=" + URL.replace(IP, ip),
            "--http-host=" + ip,
            "--http-port=18086",
            "--http-management-host=" + ip,
            "--http-management-port=19086",
            "--log=console,file",
            "--log-level=INFO,org.keycloak.events:DEBUG",
            "--log-file=" + str(folder / "keycloak.log"),
            "--log-file-output=json",
        ]
    )
    initial = secrets.token_urlsafe(32)
    env = kc._env()
    for k in ("TEMP", "TMP", "TMPDIR", "HOME", "USERPROFILE", "APPDATA", "LOCALAPPDATA"):
        env[k] = str(folder / "tmp")
    env.update(KC_BOOTSTRAP_ADMIN_CLIENT_ID="alta-aula", KC_BOOTSTRAP_ADMIN_CLIENT_SECRET=initial)
    with (
        (folder / "arranque.log").open("xb") as log,
        subprocess.Popen(
            args,
            cwd=folder,
            env=env,
            stdin=subprocess.DEVNULL,
            stdout=log,
            stderr=subprocess.STDOUT,
            creationflags=subprocess.CREATE_NO_WINDOW,
        ) as p,
    ):
        try:
            for _ in range(250):
                if p.poll() is not None:
                    raise RuntimeError("El proveedor de aula no arrancó.")
                try:
                    if request("GET", "/health/ready", port=19086, ip=ip)["status"] == "UP":
                        break
                except (OSError, RuntimeError):
                    pass
                time.sleep(0.4)
            else:
                raise TimeoutError("Venció la espera de Keycloak de aula.")
            yield Directory(
                folder,
                initial,
                admin,
                admin_pass,
                engineer,
                engineer_pass,
                operator_password,
                ip=ip,
                automatico=automatico,
            )
        finally:
            (folder / "detener").touch()
            try:
                p.wait(timeout=28)
            except subprocess.TimeoutExpired:
                p.kill()
                p.wait()
