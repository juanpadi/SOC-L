"""Cliente OIDC de Meridiano. Sólo usa los destinos fijos de la instancia local."""

import base64
import hashlib
import http.client
import json
import secrets
import threading
import time
from urllib.parse import urlencode

import jwt

from integraciones.identidad import BASE, HOST, ISSUER, safe, secret

PATH = "/realms/socl/protocol/openid-connect/"
CALLBACK = "http://127.0.0.1:8765/auth/callback"
CLIENT = "socl"


class Invalid(ValueError):
    """Respuesta no válida, revocada o vencida."""


class Denied(Invalid):
    """Sin un único rol de misión."""


def role(claims, *, client=CLIENT):
    groups = claims.get("groups")
    if isinstance(groups, list):
        roles = [r for r in ("operador", "observador") if "socl-" + r in groups]
        if "socl-turno" in groups:
            if client in ("socl-turno", "socl-campus") and groups == ["socl-turno"]:
                return "turno"
            raise Denied()
        if len(roles) == 1:
            return roles[0]
    raise Denied()


def _http(endpoint, body=None):
    c = http.client.HTTPConnection(HOST, 18082, timeout=2)
    try:
        if body is None:
            c.request("GET", PATH + endpoint)
        else:
            c.request(
                "POST",
                PATH + endpoint,
                urlencode(body),
                {"Content-Type": "application/x-www-form-urlencoded"},
            )
        response = c.getresponse()
        data = response.read(128 * 1024)
        if response.status >= 500:
            raise OSError("Keycloak sin servicio")
        if response.status == 204 and endpoint == "logout":
            return {}
        if response.status != 200:
            raise Invalid()
        result = json.loads(data)
        if not isinstance(result, dict):
            raise Invalid()
        return result
    except http.client.HTTPException as exc:
        raise OSError("Respuesta de Keycloak incompleta") from exc
    finally:
        c.close()


def reservation(name):
    code = hashlib.sha256(name.encode("utf-8")).hexdigest()
    return safe(BASE / ("usuario-" + code + ".uid"))


class Provider:
    def __init__(self, key, *, client=CLIENT, callback=CALLBACK):
        self.key = key
        self.client = client
        self.callback = callback
        self.pending = {}
        self.lock = threading.Lock()

    @classmethod
    def configured(cls):
        if not BASE.exists():
            return None
        try:
            return cls(secret("socl"))
        except (ValueError, OSError):
            print("Clave OIDC no disponible. Sólo queda el acceso de emergencia.")
            return cls(None)

    def reserved(self, name):
        return reservation(name).is_file()

    def _post(self, endpoint, **params):
        return _http(endpoint, dict(client_id=self.client, client_secret=self.key, **params))

    def begin(self):
        if not self.key:
            raise OSError("Cliente de misión sin configurar.")
        # No enviar el navegador a un proveedor que ya dejó de responder.
        _http("certs")
        state, nonce, verifier, browser = (secrets.token_urlsafe(32) for _ in range(4))
        challenge = (
            base64.urlsafe_b64encode(hashlib.sha256(verifier.encode()).digest())
            .decode()
            .rstrip("=")
        )
        now = time.monotonic()
        with self.lock:
            self.pending = {k: v for k, v in self.pending.items() if v[0] > now}
            if len(self.pending) >= 128:
                raise OSError("Demasiados inicios pendientes")
            self.pending[state] = (now + 300, browser, nonce, verifier)
        return ISSUER + "/protocol/openid-connect/auth?" + urlencode(
            dict(
                client_id=self.client,
                redirect_uri=self.callback,
                response_type="code",
                scope="openid profile",
                nonce=nonce,
                state=state,
                code_challenge_method="S256",
                code_challenge=challenge,
            )
        ), browser

    def finish(self, args, cookie):
        with self.lock:
            pending = self.pending.pop(args.get("state", ""), None)
        if (
            not pending
            or pending[0] <= time.monotonic()
            or not secrets.compare_digest(pending[1].encode(), cookie.encode())
        ):
            raise Invalid()
        _, _, nonce, verifier = pending
        if not args.get("code") or args.get("iss") != ISSUER:
            raise Invalid()
        try:
            tokens = self._post(
                "token",
                grant_type="authorization_code",
                code=args["code"],
                code_verifier=verifier,
                redirect_uri=self.callback,
            )
            raw = tokens["id_token"]
            header = jwt.get_unverified_header(raw)
            jwk = next(
                k
                for k in _http("certs")["keys"]
                if k["kid"] == header["kid"]
                and k["kty"] == "RSA"
                and k.get("use") == "sig"
                and k.get("alg") == "RS256"
            )
            claims = jwt.decode(
                raw,
                jwt.PyJWK.from_dict(jwk).key,
                algorithms=["RS256"],
                audience=self.client,
                issuer=ISSUER,
                options={"require": ["sub", "iat", "exp", "iss", "aud", "azp", "nonce"]},
            )
            if claims["azp"] != self.client or claims["nonce"] != nonce or not claims["sub"]:
                raise Invalid()
            account = Federated(self, tokens, claims["sub"], role(claims, client=self.client))
            # Momento del ingreso original firmado. Una renovación no lo adelanta.
            account.auth_time = claims.get("auth_time")
            account.auth_session = claims.get("sid")
            account.check()
            return claims["preferred_username"], account
        except (KeyError, TypeError, StopIteration, jwt.PyJWTError) as exc:
            raise Invalid() from exc


class Federated:
    def __init__(self, provider, tokens, sub, permission):
        self.provider = provider
        self.sub = sub
        self.role = permission
        self.lock = threading.Lock()
        self._update(tokens)

    def _update(self, tokens):
        lifetime = tokens.get("expires_in")
        if (
            type(lifetime) is not int
            or not 0 < lifetime <= 3600
            or not all(
                isinstance(tokens.get(k), str) and tokens[k]
                for k in ("access_token", "refresh_token")
            )
        ):
            raise Invalid()
        self.access = tokens["access_token"]
        self.refresh = tokens["refresh_token"]
        self.exp = time.monotonic() + lifetime

    def check(self):
        # No se reutiliza una autorización en caché si cae el proveedor.
        with self.lock:
            if time.monotonic() >= self.exp and self.provider.client != "socl-campus":
                raise Invalid()
            if self.exp - time.monotonic() < 30:
                self._update(
                    self.provider._post(
                        "token", grant_type="refresh_token", refresh_token=self.refresh
                    )
                )
            current = self.provider._post("token/introspect", token=self.access)
            if (
                current.get("active") is not True
                or current.get("sub") != self.sub
                or current.get("client_id") != self.provider.client
                or current.get("iss") != ISSUER
                or role(current, client=self.provider.client) != self.role
            ):
                raise Invalid()

    def logout(self):
        with self.lock:
            self.provider._post("logout", refresh_token=self.refresh)
