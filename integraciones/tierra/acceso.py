"""Autorización de las operaciones nativas de aula mediante código OIDC y PKCE."""

import base64
import hashlib
import secrets
import threading
import time
from contextlib import contextmanager
from http.server import BaseHTTPRequestHandler, HTTPServer
from socketserver import TCPServer
from urllib.parse import parse_qs, urlencode, urlsplit

from .identidad import AUTH, IP, PRO, REDIRECT, request

START = "http://127.0.0.6:18087/entrar"
CLIENT = "terminal-aula"


class CallbackServer(HTTPServer):
    """El retorno OIDC de aula sólo escucha en la dirección local asignada."""

    allow_reuse_address = False

    def server_bind(self):
        TCPServer.server_bind(self)
        self.server_name, self.server_port = self.server_address[:2]


class Operator:
    def __init__(self, directory):
        self.idp = directory
        self.ip = PRO if getattr(directory, "ip", IP) == PRO else IP
        self.session = None
        self.expires = 0

    def confirm(self, code, verifier):
        grant = request(
            "POST",
            "/realms/aula/protocol/openid-connect/token",
            dict(
                grant_type="authorization_code",
                client_id=CLIENT,
                code=code,
                code_verifier=verifier,
                redirect_uri=REDIRECT.replace(IP, self.ip),
            ),
            form=True,
            ip=self.ip,
        )
        sub = request(
            "GET",
            "/realms/aula/protocol/openid-connect/userinfo",
            token=grant["access_token"],
            ip=self.ip,
        )["sub"]
        if sub != self.idp.engineer_id:
            raise PermissionError("Se requiere la identidad de ingeniería del aula.")
        current = self.sessions()
        if len(current) != 1:
            raise PermissionError("Se requiere una sesión de ingeniería inequívoca.")
        self.session = current[0]
        self.expires = time.monotonic() + 900

    def sessions(self):
        users = "/users/" + self.idp.engineer_id
        if not self.idp.get(users)["enabled"]:
            return []
        if not any(g["path"] == "/ingenieria-tierra" for g in self.idp.get(users + "/groups")):
            return []
        return [
            s["id"]
            for s in self.idp.get(users + "/sessions")
            if CLIENT in s.get("clients", {}).values()
        ]

    def require(self):
        if (
            not self.session
            or time.monotonic() >= self.expires
            or self.session not in self.sessions()
        ):
            raise PermissionError("Se requiere una sesión nominativa de ingeniería vigente.")


@contextmanager
def connect(operator):
    state = secrets.token_urlsafe(32)
    verifier = secrets.token_urlsafe(48)
    digest = hashlib.sha256(verifier.encode()).digest()
    challenge = base64.urlsafe_b64encode(digest).decode().rstrip("=")
    login = (
        AUTH.replace(IP, operator.ip)
        + "/protocol/openid-connect/auth?"
        + urlencode(
            dict(
                client_id=CLIENT,
                response_type="code",
                scope="openid",
                redirect_uri=REDIRECT.replace(IP, operator.ip),
                state=state,
                code_challenge=challenge,
                code_challenge_method="S256",
                prompt="login",
            )
        )
    )
    result = threading.Event()
    used = False

    class Handler(BaseHTTPRequestHandler):
        timeout = 6

        def log_message(self, *args):
            pass

        def do_GET(self):
            nonlocal used
            url = urlsplit(self.path)
            if self.headers.get("Host") != operator.ip + ":18087" or used or url.netloc:
                self.send_error(403)
                return
            if self.path == "/entrar":
                self.send_response(302)
                self.send_header("Location", login)
                self.send_header("Cache-Control", "no-store")
                self.end_headers()
                return
            qs = parse_qs(url.query)
            if (
                url.path != "/retorno"
                or qs.get("state") != [state]
                or qs.get("iss") != [AUTH.replace(IP, operator.ip)]
                or len(qs.get("code", [])) != 1
            ):
                self.send_error(403)
                return
            used = True
            try:
                operator.confirm(qs["code"][0], verifier)
                operator.require()
            except Exception:
                self.send_error(403)
                result.set()
                return
            self.send_response(200)
            self.send_header("Cache-Control", "no-store")
            self.send_header("Content-Type", "text/plain; charset=utf-8")
            self.send_header("Referrer-Policy", "no-referrer")
            self.end_headers()
            self.wfile.write(
                "Sesión de ingeniería confirmada. Volvé a la terminal del aula.".encode()
            )
            result.set()

    with CallbackServer((operator.ip, 18087), Handler) as srv:
        srv.timeout = 2

        def process():
            while not result.is_set():
                srv.handle_request()

        thread = threading.Thread(target=process, daemon=True)
        thread.start()
        try:
            yield result
        finally:
            result.set()
            thread.join(3)
