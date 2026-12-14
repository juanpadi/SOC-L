"""Entrada local del puesto. El estudio sólo necesita Python y el navegador."""

import hashlib
import hmac
import json
import os
import re
import secrets
import shutil
import socket
import socketserver
import subprocess
import sys
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

from scripts.requisitos import preflight, python_ok
from socl.ubicacion import en_unidad_local

from .programas import CAPTURAS, MODES, PROFILES, PROGRAMS, choose

ROOT = Path(__file__).resolve().parents[2]
WEB = Path(__file__).parent / "web"
UI = ROOT / "socl/ui"
LOCAL = ROOT / ".local"
EXE = ROOT / ".venv/Scripts/python.exe"
ADDRESS = "127.0.0.17"
DOCS = {
    "primeros-pasos": "docs/etapa9/guia.md",
    "operacion": "docs/etapa8/operacion.md",
    "ingenieria": "docs/etapa8/ingenieria.md",
    "seguridad": "docs/etapa8/seguridad.md",
    "directorio": "docs/etapa9/identidad.md",
    "monitoreo": "docs/etapa9/tierra.md",
    "taller": "docs/etapa9/tutoriales.md",
}
RESOURCES = {
    "/": WEB / "inicio.html",
    **{"/" + name: WEB / name for name in ("inicio.css", "inicio.js", "academia.js")},
    **{"/puesto/" + name: UI / name for name in ("plex-sans.woff2", "austral.css", "austral.js")},
    "/puesto/mono.woff2": ROOT / "austral/ui/fonts/plex-mono.woff2",
    **{
        "/puesto/" + name: UI / "brand" / name for name in ("socl.svg", "orbita.png", "austral.svg")
    },
    **{"/manual/" + key: ROOT / name for key, name in DOCS.items()},
}
TYPES = {
    ".css": "text/css",
    ".js": "text/javascript",
    ".html": "text/html",
    ".png": "image/png",
    ".svg": "image/svg+xml",
    ".woff2": "font/woff2",
    ".md": "text/plain",
}


def checks():
    needed = {
        "Python 3.12 x64 desde 3.12.16": python_ok(),
        "Entorno de misión": EXE.is_file(),
        "Open MCT": (ROOT / "node_modules/openmct/dist/openmct.js").is_file(),
        "Mapa orbital": (ROOT / "node_modules/world-atlas/countries-110m.json").is_file(),
        "Keycloak · configuración": (LOCAL / "campus/acceso/cliente.dpapi").is_file(),
        "Yamcs · configuración": (LOCAL / "etapa7/yamcs-campus/cliente.dpapi").is_file(),
        "Copia de aula": (LOCAL / "etapa5/copias/cierre-01").exists(),
    }
    return dict(
        requirements=needed,
        ready=all(list(needed.values())[:4]),
        professional=all(needed.values()),
        disk=round(shutil.disk_usage(ROOT).free / 2**30, 1),
    )


def catalogue():
    return dict(
        profiles=PROFILES,
        modes=MODES,
        programs={
            k: dict(name=v.name, level=v.level, objective=v.objective, tools=v.tools)
            for k, v in PROGRAMS.items()
        },
    )


def learning(d):
    """Sólo preferencia y autoestudio. Nunca importa notas a la evaluación de misión."""
    from integraciones.continuidad.custodia import protect, recover

    scope = os.environ.get("SOCL_VALIDACION_ESSENTIAL", "")
    owner = hashlib.sha256((os.getlogin() + "/" + scope).encode()).hexdigest()[:24]
    folder = LOCAL / "estudio"
    path = folder / (owner + ".local")
    if path.resolve() != path or path.is_symlink() or folder.is_junction():
        raise ValueError
    purpose = b"soc-l/estudio1"
    data = {"learned": [], "prefs": {}}
    if path.is_file():
        data = json.loads(recover(path.read_bytes(), purpose))
    if "lesson" in d:
        code = d["lesson"]
        if not isinstance(code, str) or not re.fullmatch(r"(F0[1-4]|M0[1-6]|[CT]0[1-5])", code):
            raise ValueError
        if code not in data["learned"]:
            data["learned"].append(code)
    if "prefs" in d:
        x = d["prefs"]
        if (
            not isinstance(x, dict)
            or x.get("theme") not in ("oscuro", "claro", "turno")
            or x.get("contrast") not in ("normal", "alto")
            or x.get("size") not in ("100", "112", "125", "150", "200")
        ):
            raise ValueError
        data["prefs"] = {k: x[k] for k in ("theme", "contrast", "size")}
    if "lesson" in d or "prefs" in d:
        folder.mkdir(exist_ok=True, parents=True)
        tmp = folder / (secrets.token_hex(16) + ".tmp")
        with tmp.open("xb") as out:
            out.write(protect(json.dumps(data).encode(), purpose))
        tmp.replace(path)
    return data


class Welcome:
    """El permiso temporal sólo abre el lanzador y prácticas del usuario local."""

    def __init__(self):
        if not en_unidad_local(ROOT) or LOCAL.resolve() != LOCAL:
            raise ValueError("Instalá SOC-L en una carpeta local sin enlaces.")
        self.lock = threading.Lock()
        self.ticket = secrets.token_urlsafe(32)
        self.session = secrets.token_urlsafe(32)
        self.born = self.last = time.monotonic()
        self.job = self.admin = None
        self.pending = False
        self.fault = ""
        self.done = False

    def authorize(self, key):
        if not isinstance(key, str) or not key.isascii():
            return False
        if (
            self.ticket
            and time.monotonic() - self.born < 60
            and hmac.compare_digest(key, self.ticket)
        ):
            self.ticket = None
            return True
        return False

    def read(self):
        report = checks()
        previous = {}
        valid = False
        if report["ready"] and (ROOT / ".venv/pyvenv.cfg").is_file():
            try:
                from .escritorio import connected
                from .sesion import info

                previous = info()
                valid = connected(previous)
            except (ImportError, OSError, ValueError, KeyError):
                self.fault = "Comprobá la instalación y la custodia desde Administración."
        if self.job is not None:
            if self.job.poll() is not None:
                if self.job.returncode:
                    self.fault = "La práctica no se pudo iniciar o se interrumpió. Abrí el diagnóstico en Administración."
                    if not previous:
                        try:
                            last = info(False)
                            if last.get("state") == "error":
                                self.fault = last["phase"]
                        except (NameError, OSError, ValueError, KeyError):
                            pass
                self.job = None
                self.pending = False
            elif self.pending and previous:
                from .sesion import cancel

                cancel()
                self.pending = False
        live = bool(previous or self.job)
        return dict(
            **report,
            playing=live,
            healthy=valid,
            phase=previous.get("phase")
            or ("Iniciando el supervisor" if live else "Sin práctica activa"),
            profile=previous.get("profile"),
            seconds=previous.get("seconds"),
            startup=previous.get("startup"),
            infrastructure=previous.get("infrastructure"),
            plan=previous.get("plan"),
            remaining=previous.get("remaining"),
            reservation=previous.get("reservation")
            if previous.get("state") == "preparado"
            else None,
            services=previous.get("services", {}),
            error=self.fault,
        )

    def perform(self, d):
        action = d.get("action")
        if action == "learning":
            return learning(d)
        if action == "catalogue":
            return catalogue()
        if action == "close":
            self.done = True
            return {"closed": True}
        state = self.read()
        if action == "status":
            return state
        if action == "admin":
            if self.admin is None or self.admin.poll() is not None:
                self.admin = subprocess.Popen(
                    [sys.executable, "-B", "-m", "socl.campus.escritorio"],
                    cwd=ROOT,
                    creationflags=subprocess.CREATE_NO_WINDOW,
                )
            return dict(opened=True)
        if action == "open" and state["healthy"]:
            from .escritorio import connected
            from .sesion import grant, info

            current = info()
            if connected(current):
                return dict(url=grant(current))
        if action == "stop" and state["playing"]:
            from .sesion import cancel, info

            if info():
                cancel()
            else:
                self.pending = True
            return dict(stopping=True)
        if action == "begin" and state["reservation"]:
            from .reserva import request

            request(d["reservation"])
            return dict(starting=True)
        if action in ("start", "prepare") and not state["playing"] and state["ready"]:
            profile, code, mode = d["profile"], d["code"], d["mode"]
            if not all(isinstance(x, str) for x in (profile, code, mode)):
                raise ValueError
            if action == "prepare" and profile == "Essential":
                raise ValueError
            if profile != "Essential" and not state["professional"]:
                raise ValueError
            # El sorteo se resuelve una sola vez y sólo en el proceso de misión.
            choose(profile, "NOM" if code == "Sorteo" else code, mode, d["delay"], d["variant"])
            from .escritorio import spawn

            args = [
                "preparar" if action == "prepare" else "iniciar",
                "--perfil",
                profile,
                "--escenario",
                code,
                "--modalidad",
                mode,
                "--demora",
                str(d["delay"]),
                "--variante",
                str(d["variant"]),
            ]
            if profile == "Cyber Range" and d.get("panel") is True:
                args.append("--panel")
            self.job = spawn(args)
            self.pending = False
            self.fault = ""
            return dict(starting=True)
        raise ValueError


class Page(BaseHTTPRequestHandler):
    def log_message(self, *args):
        pass

    def setup(self):
        super().setup()
        self.connection.settimeout(5)

    def reply(self, status, data=None, kind="application/json"):
        blob = data if isinstance(data, bytes) else json.dumps(data).encode("utf8")
        self.send_response(status)
        self.send_header(
            "Content-Type", kind + ("; charset=utf-8" if kind.startswith("text/") else "")
        )
        self.send_header("Content-Length", str(len(blob)))
        self.send_header("Cache-Control", "no-store")
        self.send_header("Referrer-Policy", "no-referrer")
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("Cross-Origin-Resource-Policy", "same-origin")
        self.send_header(
            "Content-Security-Policy",
            "default-src 'none'; style-src 'self'; font-src 'self'; img-src 'self'; script-src 'self'; connect-src 'self'; frame-ancestors 'none'; form-action 'none'; base-uri 'none'",
        )
        self.end_headers()
        self.wfile.write(blob)

    def trusted(self):
        return self.client_address[0] in ("127.0.0.1", ADDRESS) and self.headers.get_all(
            "Host"
        ) == [self.server.authority]

    def do_GET(self):
        if not self.trusted():
            return self.reply(403)
        f = RESOURCES.get(self.path)
        if re.fullmatch(r"/clase/[a-z0-9-]+\.png", self.path):
            name = self.path.split("/")[-1]
            f = (
                ROOT / "docs/etapa9" / CAPTURAS[name]
                if name in CAPTURAS
                else ROOT / "docs/etapa8/academia/capturas" / name
            )
        if f is None or f.resolve() != f or not f.is_file():
            return self.reply(404)
        self.reply(200, f.read_bytes(), TYPES[f.suffix])

    def do_POST(self):
        if not self.trusted() or self.headers.get_all("Origin") != [
            "http://" + self.server.authority
        ]:
            return self.reply(403)
        if (
            self.path != "/local"
            or self.headers.get("Content-Type") != "application/json"
            or self.headers.get("Transfer-Encoding")
        ):
            return self.reply(400)
        w = self.server.desk
        try:
            n = int(self.headers.get("Content-Length", "0"))
            if not 1 <= n <= 1024:
                raise ValueError
            d = json.loads(self.rfile.read(n))
            if type(d) is not dict:
                raise ValueError
            with w.lock:
                if d.get("action") == "enter" and w.authorize(d.get("key")):
                    return self.reply(200, dict(session=w.session))
                k = self.headers.get("X-Puesto", "")
                if (
                    w.ticket
                    or not k.isascii()
                    or not hmac.compare_digest(k, w.session)
                    or time.monotonic() - w.born >= 8 * 3600
                ):
                    return self.reply(403)
                w.last = time.monotonic()
                data = w.perform(d)
        except (KeyError, ValueError, TypeError, RecursionError):
            return self.reply(409)
        except (OSError, RuntimeError, ImportError):
            return self.reply(503)
        self.reply(200, data)


class Server(ThreadingHTTPServer):
    allow_reuse_address = False
    request_queue_size = 24

    def server_bind(self):
        if hasattr(socket, "SO_EXCLUSIVEADDRUSE"):
            self.socket.setsockopt(socket.SOL_SOCKET, socket.SO_EXCLUSIVEADDRUSE, 1)
        # Evitar la resolución inversa que HTTPServer hace al arrancar.
        socketserver.TCPServer.server_bind(self)
        self.server_name, self.server_port = self.server_address[:2]

    def __init__(self):
        super().__init__((ADDRESS, 0), Page)
        self.authority = f"{ADDRESS}:{self.server_port}"
        self.desk = Welcome()
        self.timeout = 0.4

    def url(self):
        return "http://" + self.authority + "/#entrada=" + self.desk.ticket

    def listen(self):
        while not self.desk.done and time.monotonic() - self.desk.last < 180:
            self.handle_request()


def main():
    if not preflight():
        raise SystemExit(1)
    with Server() as server:
        os.startfile(server.url())
        server.listen()


if __name__ == "__main__":
    main()
