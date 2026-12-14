"""Publicación local de las interfaces nativas. No implementa un proxy de propósito general."""

import base64
import hmac
import re
import secrets
import threading
import time
from dataclasses import dataclass
from http.cookies import SimpleCookie
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from socketserver import TCPServer
from urllib.parse import urlsplit

ADDRESSES = {"zabbix": ("127.0.0.13", 18083), "wazuh": ("127.0.0.14", 18444)}
IDLE = 900
MAX_TIME = 4 * 3600
LANDING = b"""<!doctype html><meta charset=utf-8><title>SOCL</title>
<p>Validando acceso al entorno de entrenamiento.</p>
<script>
const code=location.hash.slice(1);
history.replaceState(null,'','/');
fetch('/_acceso',{method:'POST',body:code}).then(async r=>{
 if (!r.ok) throw Error();
 const x=await r.text();
 location.replace(x);
}).catch(()=>document.querySelector('p').textContent='Acceso vencido. Volv\\u00e9 al puesto y abr\\u00ed otra vez la herramienta.');
</script>"""


class Expired(PermissionError):
    """El reloj local venció sin una revocación explícita."""


@dataclass
class Session:
    alias: str
    valid: object
    expires: float
    sid: str = ""
    deadline: float = 0

    def allowed(self):
        if time.monotonic() >= self.expires:
            return False
        try:
            return self.valid() is True
        except Exception:
            return False


class Local(ThreadingHTTPServer):
    allow_reuse_address = False
    request_queue_size = 32

    def server_bind(self):
        # Los dos orígenes tienen dirección IPv4 literal y fija. HTTPServer
        # intentaría resolver el nombre inverso durante cada arranque.
        TCPServer.server_bind(self)
        self.server_name, self.server_port = self.server_address[:2]

    def handle_error(self, *args):
        pass


class Bridge:
    def __init__(self, kind, channel):
        self.kind = kind
        self.channel = channel
        self.lock = threading.Lock()
        self.pending = {}
        self.users = {}
        self.key = secrets.token_bytes(32)
        self.limit = threading.BoundedSemaphore(12)
        ip, port = ADDRESSES[kind]
        self.host = ip + ":" + str(port)
        self.origin = "http://" + self.host
        self.server = Local((ip, port), Handler)
        self.server.bridge = self
        self.thread = threading.Thread(target=self.server.serve_forever, daemon=True)
        self.thread.start()

    def close(self):
        self.server.shutdown()
        self.server.server_close()
        self.thread.join(2)
        with self.lock:
            self.pending.clear()
            self.users.clear()

    def issue(self, subject, valid):
        if not isinstance(subject, str) or not 1 <= len(subject) <= 300 or not callable(valid):
            raise PermissionError("Identidad de acceso inválida.")
        alias = "s" + hmac.digest(self.key, subject.encode(), "sha256").hex()[:16]
        session = Session(alias, valid, time.monotonic() + 45)
        if not session.allowed():
            raise PermissionError("Acceso denegado.")
        code = secrets.token_hex(32)
        with self.lock:
            self.pending = {k: v for k, v in self.pending.items() if v.expires > time.monotonic()}
            if len(self.pending) >= 32:
                raise RuntimeError("Quedan aperturas pendientes.")
            self.pending[code] = session
        return self.origin + "/#" + code

    def redeem(self, code):
        with self.lock:
            session = self.pending.pop(code, None)
        if not session or not session.allowed():
            raise PermissionError()
        self.sweep()
        row = self.channel.call("pro-open", kind=self.kind, alias=session.alias)
        session.sid = row["id"]
        now = time.monotonic()
        session.expires = now + IDLE
        session.deadline = now + MAX_TIME
        cookie = secrets.token_hex(32)
        with self.lock:
            self.users[cookie] = session
        return cookie, row["path"]

    def sweep(self):
        with self.lock:
            expired = [
                self.users.pop(k)
                for k, v in list(self.users.items())
                if v.expires <= time.monotonic()
            ]
        for user in expired:
            self.channel.call("pro-close", sid=user.sid)

    def get(self, cookie):
        with self.lock:
            session = self.users.get(cookie)
        if not session:
            raise Expired()
        authorized = session.allowed()
        with self.lock:
            now = time.monotonic()
            if self.users.get(cookie) is not session:
                raise Expired()
            if authorized and now < session.expires:
                session.expires = min(now + IDLE, session.deadline)
                return session
            gone = self.users.pop(cookie, None)
        if gone:
            self.channel.call("pro-close", sid=gone.sid)
        if now >= session.expires:
            raise Expired()
        raise PermissionError()


class Handler(BaseHTTPRequestHandler):
    timeout = 10

    def log_message(self, *args):
        pass

    def reply(
        self,
        code,
        body=b"",
        media="text/plain; charset=utf-8",
        cookie=None,
        location=None,
        extras=None,
    ):
        self.send_response(code)
        self.send_header("Content-Type", media)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("Referrer-Policy", "no-referrer")
        self.send_header(
            "Content-Security-Policy",
            "frame-ancestors 'none'; base-uri 'self'; form-action 'self'; connect-src 'self'; object-src 'none'",
        )
        if cookie is not None:
            self.send_header(
                "Set-Cookie",
                f"socl8={cookie}; HttpOnly; SameSite=Strict; Path=/; Max-Age={IDLE if cookie else 0}",
            )
        if location:
            self.send_header("Location", location)
        for key, val in (extras or {}).items():
            if key.lower() in {
                "osd-name",
                "osd-version",
                "x-frame-options",
                "content-security-policy",
                "content-encoding",
            }:
                self.send_header(key, val)
        self.end_headers()
        self.wfile.write(body)

    def notice(self, status, message):
        return self.reply(
            status,
            (
                "<!doctype html><html lang=es><meta charset=utf-8><title>SOCL</title>"
                "<main><h1>"
                + message
                + "</h1><p>Volvé al Hub para verificar tu sesión y abrir la herramienta.</p></main></html>"
            ).encode(),
            "text/html; charset=utf-8",
            cookie="" if status == 401 else None,
        )

    def do_GET(self):
        bridge = self.server.bridge
        # Un cambio de panel puede solapar la última ráfaga de widgets con la
        # descarga de scripts de la vista siguiente. Mantener el tope de E/S.
        if not bridge.limit.acquire(timeout=5):
            return self.reply(429)
        try:
            self.forward(bridge)
        except Expired:
            self.notice(401, "Sesión vencida o ausente.")
        except PermissionError:
            self.notice(403, "Esta sesión no está autorizada para esa operación.")
        except (OSError, RuntimeError, ValueError, KeyError):
            self.notice(503, "La interfaz de la práctica no está disponible.")
        finally:
            bridge.limit.release()

    do_POST = do_GET

    def do_PUT(self):
        self.notice(403, "Interfaz de consulta. No se permiten modificaciones.")

    do_PATCH = do_DELETE = do_PUT

    def forward(self, bridge):
        if self.headers.get_all("Host") != [bridge.host] or self.headers.get("Transfer-Encoding"):
            raise PermissionError()
        if self.command == "POST" and self.headers.get("Origin") != bridge.origin:
            raise PermissionError()
        if self.path == "/":
            if self.command != "GET":
                raise PermissionError()
            return self.reply(200, LANDING, "text/html; charset=utf-8")
        if self.headers.get("Sec-Fetch-Site") not in (None, "none", "same-origin"):
            raise PermissionError()
        length = int(self.headers.get("Content-Length", "0"))
        if (
            length < 0
            or length > 600000
            or not self.path.startswith("/")
            or self.path.startswith("//")
        ):
            raise PermissionError()
        if len(self.headers.get_all("Content-Length", [])) > 1:
            raise PermissionError()
        body = self.rfile.read(length)
        if len(body) != length:
            return self.reply(400)
        if self.path == "/_acceso":
            if self.command != "POST" or not re.fullmatch(rb"[a-f0-9]{64}", body):
                raise PermissionError()
            cookie, path = bridge.redeem(body.decode())
            return self.reply(200, path.encode(), cookie=cookie)
        cookie = SimpleCookie(self.headers.get("Cookie", "")).get("socl8")
        if not cookie:
            raise Expired()
        session = bridge.get(cookie.value)
        if bridge.kind == "zabbix" and self.path.split("?")[0] in {
            "/api_jsonrpc.php",
            "/index.php",
            "/index_sso.php",
            "/index_http.php",
        }:
            raise PermissionError()
        media = self.headers.get("Content-Type", "application/octet-stream")
        if len(media) > 200 or "\n" in media or "\r" in media:
            raise PermissionError()
        row = bridge.channel.call(
            "pro-web",
            sid=session.sid,
            method=self.command,
            path=self.path,
            media=media,
            body=base64.b64encode(body).decode("ascii"),
        )
        location = row.get("location")
        if row["status"] == 401 or (
            location
            and urlsplit(location).path in ("/index.php", "index.php", "/app/login", "/auth/login")
        ):
            raise Expired()
        if location:
            parsed = urlsplit(location)
            if parsed.scheme or parsed.netloc or "\\" in location:
                raise PermissionError()
        self.reply(
            row["status"],
            base64.b64decode(row["body"], validate=True),
            row["type"],
            cookie=cookie.value,
            location=location,
            extras=row.get("headers"),
        )
