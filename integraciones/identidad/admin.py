"""Administración fuera de la consola web. El motor sólo obtiene la clave del cliente OIDC."""

import http.client
import json
import re
import secrets
from urllib.parse import urlencode

from . import BASE, HOST, safe, secret

GROUPS = ("socl-operador", "socl-observador", "yamcs-lectura", "zabbix-lectura", "wazuh-lectura")
PREFIX = "/admin/realms/socl"


class AdminError(RuntimeError):
    def __init__(self, status, method):
        self.status = status
        super().__init__(f"Keycloak rechazó la operación {method} (HTTP {status}).")


def _call(method, path, data=None, *, token=None):
    c = http.client.HTTPConnection(HOST, 18082, timeout=8)
    try:
        headers = {"Accept": "application/json"}
        body = None
        if token:
            headers["Authorization"] = "Bearer " + token
            if data is not None:
                headers["Content-Type"] = "application/json"
                body = json.dumps(data).encode()
        else:
            headers["Content-Type"] = "application/x-www-form-urlencoded"
            body = urlencode(data)
        c.request(method, path, body, headers)
        response = c.getresponse()
        raw = response.read()
        if not 200 <= response.status < 300:
            raise AdminError(response.status, method)
        return json.loads(raw) if raw else None
    finally:
        c.close()


def _token(initial=False):
    name, realm, key = (
        ("socl-inicial", "master", "bootstrap") if initial else ("socl-gestion", "socl", "gestion")
    )
    return _call(
        "POST",
        f"/realms/{realm}/protocol/openid-connect/token",
        dict(grant_type="client_credentials", client_id=name, client_secret=secret(key)),
    )["access_token"]


def request(method, path, data=None):
    return _call(method, PREFIX + path, data, token=_token())


def client(config):
    path = "/clients?" + urlencode({"clientId": config["clientId"]})
    found = request("GET", path)
    if found:
        uid = found[0]["id"]
        request("PUT", "/clients/" + uid, config)
        return uid
    request("POST", "/clients", config)
    return request("GET", path)[0]["id"]


def bootstrap():
    # Retirar el alta efímera con alcance master. El servicio de gestión queda
    # limitado al realm socl, sin contraseña humana ni flujo interactivo.
    if not (BASE / "bootstrap.key").exists():
        return
    key = _token(True)

    def do(method, path, data=None):
        return _call(method, "/admin/realms" + path, data, token=key)

    if not any(r["realm"] == "socl" for r in do("GET", "")):
        do(
            "POST",
            "",
            dict(
                realm="socl",
                enabled=True,
                sslRequired="external",
                registrationAllowed=False,
                resetPasswordAllowed=False,
                loginWithEmailAllowed=False,
                passwordPolicy="length(14) and notUsername and passwordHistory(3)",
                bruteForceProtected=True,
                failureFactor=5,
                waitIncrementSeconds=60,
                permanentLockout=False,
                accessTokenLifespan=300,
                ssoSessionIdleTimeout=900,
                ssoSessionMaxLifespan=3600,
                rememberMe=False,
                eventsEnabled=True,
                eventsExpiration=1209600,
                eventsListeners=["jboss-logging"],
                adminEventsEnabled=True,
                adminEventsDetailsEnabled=False,
                internationalizationEnabled=True,
                supportedLocales=["es", "en"],
                defaultLocale="es",
            ),
        )
    mgmt = dict(
        clientId="socl-gestion",
        publicClient=False,
        serviceAccountsEnabled=True,
        standardFlowEnabled=False,
        directAccessGrantsEnabled=False,
        implicitFlowEnabled=False,
        secret=secret("gestion", create=True),
        protocol="openid-connect",
    )
    path = "/socl/clients?clientId=socl-gestion"
    if not do("GET", path):
        do("POST", "/socl/clients", mgmt)
    uid = do("GET", path)[0]["id"]
    scope = next(s for s in do("GET", "/socl/client-scopes") if s["name"] == "kc-admin-api")
    do("PUT", f"/socl/clients/{uid}/default-client-scopes/" + scope["id"])
    service = do("GET", f"/socl/clients/{uid}/service-account-user")["id"]
    realm = do("GET", "/socl/clients?clientId=realm-management")[0]["id"]
    role = do("GET", f"/socl/clients/{realm}/roles/realm-admin")
    do("POST", f"/socl/users/{service}/role-mappings/clients/{realm}", [role])
    request("GET", "/groups")
    old = do("GET", "/master/clients?clientId=socl-inicial")[0]["id"]
    do("DELETE", "/master/clients/" + old)
    safe(BASE / "bootstrap.key").unlink()


def enforce_mfa():
    # Conservamos la cookie SSO. Sólo el camino de alta de sesión por
    # usuario/contraseña exige TOTP, incluso tras eliminar un autenticador.
    path = "/authentication/flows/socl-mfa/executions"
    if not any(f["alias"] == "socl-mfa" for f in request("GET", "/authentication/flows")):
        request("POST", "/authentication/flows/browser/copy", {"newName": "socl-mfa"})
    flows = request("GET", path)
    otp = next(i for i, f in enumerate(flows) if f.get("providerId") == "auth-otp-form")
    parent = next(i for i in reversed(range(otp)) if flows[i]["level"] == 1)
    updates = [(flows[otp], "REQUIRED"), (flows[parent], "REQUIRED")]
    for f in flows[parent + 1 : otp]:
        if f.get("providerId") not in ("conditional-user-configured", "conditional-credential"):
            raise ValueError("Revisá el flujo de segundo factor instalado.")
        updates.append((f, "DISABLED"))
    for flow, mode in updates:
        if flow["requirement"] != mode:
            request("PUT", path, {**flow, "requirement": mode})
    actual = {f["id"]: f["requirement"] for f in request("GET", path)}
    if not all(actual[f["id"]] == mode for f, mode in updates):
        raise RuntimeError("No se confirmó el segundo factor.")
    request("PUT", "", {"browserFlow": "socl-mfa"})
    for c in request("GET", "/clients?clientId=admin-cli"):
        if c.get("directAccessGrantsEnabled"):
            request("PUT", "/clients/" + c["id"], {"directAccessGrantsEnabled": False})


def setup():
    from . import tema

    bootstrap()
    enforce_mfa()
    names = {g["name"] for g in request("GET", "/groups")}
    for name in GROUPS:
        if name not in names:
            request("POST", "/groups", {"name": name})
    # El primer inicio obliga a configurar un autenticador personal.
    action = request("GET", "/authentication/required-actions/CONFIGURE_TOTP")
    action.update(defaultAction=True, enabled=True)
    request("PUT", "/authentication/required-actions/CONFIGURE_TOTP", action)
    client(
        dict(
            clientId="socl",
            protocol="openid-connect",
            publicClient=False,
            secret=secret("socl", create=True),
            standardFlowEnabled=True,
            directAccessGrantsEnabled=False,
            implicitFlowEnabled=False,
            serviceAccountsEnabled=False,
            redirectUris=["http://127.0.0.1:8765/auth/callback"],
            attributes={"pkce.code.challenge.method": "S256"},
            protocolMappers=[
                {
                    "name": "audiencia-socl",
                    "protocol": "openid-connect",
                    "protocolMapper": "oidc-audience-mapper",
                    "config": {
                        "included.client.audience": "socl",
                        "access.token.claim": "true",
                        "introspection.token.claim": "true",
                        "id.token.claim": "false",
                    },
                },
                {
                    "name": "permisos",
                    "protocol": "openid-connect",
                    "protocolMapper": "oidc-group-membership-mapper",
                    "config": {
                        "claim.name": "groups",
                        "full.path": "false",
                        "access.token.claim": "true",
                        "id.token.claim": "true",
                        "introspection.token.claim": "true",
                    },
                },
            ],
        )
    )
    tema.activar(tema.publicar())
    print("Realm socl y cliente de misión configurados.")


def find(name):
    result = request("GET", "/users?" + urlencode({"username": name, "exact": "true"}))
    return result[0] if result else None


def create(name, groups, password, *, temporary=False):
    if not set(groups) <= set(GROUPS) or find(name):
        raise ValueError("Cuenta existente o grupos inválidos.")
    request(
        "POST",
        "/users",
        dict(
            username=name,
            enabled=True,
            firstName=name,
            lastName="SOCL",
            email=name + "@socl.invalid",
            emailVerified=False,
            groups=["/" + x for x in groups],
            requiredActions=["CONFIGURE_TOTP"] + (["UPDATE_PASSWORD"] if temporary else []),
            credentials=[dict(type="password", value=password, temporary=temporary)],
        ),
    )
    return find(name)["id"]


def _test_path(name):
    if not re.fullmatch(r"ensayo-[a-z0-9-]{1,20}", name):
        raise ValueError("Sólo ensayos identificados.")
    return safe(BASE / (name + ".json"))


def test_user(name, groups):
    path = _test_path(name)
    password = secrets.token_urlsafe(24)
    if path.exists():
        raise ValueError("Ensayo sin limpiar.")
    uid = create(name, groups, password)
    with path.open("x", encoding="utf8") as f:
        json.dump(dict(id=uid, password=password), f)
    return uid


def remove_test(name):
    path = _test_path(name)
    uid = json.loads(path.read_bytes())["id"]
    account = find(name)
    if account:
        if account["id"] != uid:
            raise ValueError("Identidad de ensayo distinta.")
        request("DELETE", "/users/" + uid)
    path.unlink()


if __name__ == "__main__":
    setup()
