"""HTTP local. Todas las escrituras de misión requieren rol, origen, sesión y revisión."""

import re
import secrets
import shutil
import threading
from collections import deque
from pathlib import Path
from time import monotonic, time

from argon2 import PasswordHasher
from argon2.exceptions import VerificationError
from flask import Flask, abort, g, jsonify, redirect, request, send_from_directory

from . import oidc
from .archive import IntegrityFault
from .exportar import archive_ref
from .frontend import BRAND, ICONS
from .frontend import build as build_frontend
from .integraciones import status as integration_status
from .ipc import SegmentFault
from .mission import Rejected

STATIC = Path(__file__).parent / "static"
NPM = STATIC.parents[1] / "node_modules"
ASSETS = {
    "lucide.js": "lucide/dist/umd/lucide.min.js",
    "inter.woff2": "@fontsource-variable/inter/files/inter-latin-wght-normal.woff2",
    "mono.woff2": "@fontsource/ibm-plex-mono/files/ibm-plex-mono-latin-500-normal.woff2",
    "world.json": "world-atlas/countries-110m.json",
    "topojson.js": "topojson-client/dist/topojson-client.min.js",
}
PASSWORD = PasswordHasher(time_cost=3, memory_cost=65536, parallelism=2)
ACCOUNT = re.compile(r"[a-z][a-z0-9._-]{2,31}")
TTL = 3600


def make_app(mission, port=8765, *, scenario="principal", provider=None):
    build_frontend()
    app = Flask(__name__, static_folder=None)
    app.config.update(TRUSTED_HOSTS=["127.0.0.1"], MAX_CONTENT_LENGTH=4096)
    host = f"127.0.0.1:{port}"
    cookie = f"socl_{port}"
    store = mission.store
    sessions = {}
    failures = deque()
    gate = threading.Lock()
    dummy = PASSWORD.hash(secrets.token_hex(16))
    started = monotonic()

    def audit(kind, msg, name, severity="info", reason=None):
        with store.transaction() as s:
            store.event(s, kind, msg, name, severity, reason=reason)

    @app.errorhandler(IntegrityFault)
    def compromised(_=None):
        mission.fault = (
            "Falló la verificación de integridad. Datos y control bloqueados. "
            "Detené SOC-L y restaurá una copia íntegra antes de reiniciar."
        )
        with gate:
            sessions.clear()
        return jsonify(error=mission.fault), 503

    @app.before_request
    def check():
        if request.host != host or request.remote_addr != "127.0.0.1":
            abort(403)
        # La falla puede haber sido detectada por el hilo del reloj.
        if store.compromised and (
            request.path.startswith(("/api/", "/auth/")) or request.path == "/mct"
        ):
            return compromised()
        if request.method == "POST":
            if request.headers.get("Origin") != f"http://{host}" or not request.is_json:
                return jsonify(error="Se requiere JSON del mismo origen."), 403
            g.data = request.get_json(silent=True)
            if not isinstance(g.data, dict):
                return jsonify(error="Solicitud inválida."), 400
        if request.path in ("/api/login", "/api/context"):
            return
        if request.path.startswith("/api/") or request.path == "/mct":
            token = request.cookies.get(cookie, "")
            with gate:
                user = sessions.get(token)
                if not user or monotonic() >= user["expires"]:
                    sessions.pop(token, None)
                    return jsonify(error="Sesión no válida o vencida."), 401
                g.user = user
            if not user.get("sso") and provider and provider.reserved(user["name"]):
                with gate:
                    sessions.pop(token, None)
                return jsonify(error="Usuario gestionado por Keycloak."), 401
            if user.get("sso") and request.path != "/api/logout":
                try:
                    user["sso"].check()
                except (OSError, ValueError, KeyError, TypeError):
                    with gate:
                        removed = sessions.pop(token, None)
                    if removed:
                        audit(
                            "SALIDA",
                            "Sesión OIDC inválida o proveedor no disponible",
                            user["name"],
                            "warn",
                        )
                    return jsonify(
                        error="Sesión central vencida, revocada o sin verificación."
                    ), 401
            if request.method == "POST" and not secrets.compare_digest(
                request.headers.get("X-CSRF", "").encode(), user["csrf"].encode()
            ):
                audit("RECHAZO", "Token CSRF inválido", user["name"], "warn", "csrf")
                return jsonify(error="Sesión desactualizada."), 403

    @app.after_request
    def secure(resp):
        script = "'self'" + (" 'unsafe-eval'" if request.path == "/mct" else "")
        resp.headers["Content-Security-Policy"] = (
            f"default-src 'none'; connect-src 'self'; script-src {script}; "
            "style-src 'self' 'unsafe-inline'; img-src 'self' data: blob:; "
            "worker-src 'self' blob:; font-src 'self' data:; base-uri 'none'; "
            "form-action 'self'; frame-ancestors 'none'"
        )
        resp.headers["Referrer-Policy"] = "no-referrer"
        resp.headers["X-Content-Type-Options"] = "nosniff"
        resp.headers["Cache-Control"] = (
            "no-store" if request.path.startswith(("/api/", "/auth/")) else "no-cache"
        )
        resp.headers["Cross-Origin-Resource-Policy"] = "same-origin"
        return resp

    @app.get("/")
    def console():
        return send_from_directory(STATIC, "index.html")

    @app.get("/static/<name>")
    def static_resource(name):
        if name not in {"app.js", "style.css", "mct.js"}:
            abort(404)
        return send_from_directory(STATIC, name)

    @app.get("/favicon.ico")
    @app.get("/socl/ui/brand/<name>")
    def brand(name="austral.ico"):
        if name not in (*ICONS, "socl.svg", "socl-tinta.svg"):
            abort(404)
        return send_from_directory(BRAND, name)

    @app.get("/asset/<name>")
    def asset(name):
        if name not in ASSETS:
            abort(404)
        return send_from_directory(NPM, ASSETS[name])

    @app.get("/mct")
    def mct():
        return send_from_directory(STATIC, "mct.html")

    @app.get("/openmct/<path:name>")
    def openmct(name):
        return send_from_directory(NPM / "openmct/dist", name)

    @app.get("/api/context")
    def context():
        return jsonify(scenario=scenario, sso=provider is not None)

    def begin_session(name, role, response, federated=None):
        now = monotonic()
        with gate:
            for k in list(sessions):
                if sessions[k]["expires"] <= now or k == request.cookies.get(cookie):
                    del sessions[k]
            token = secrets.token_urlsafe(32)
            sessions[token] = dict(
                name=name,
                role=role,
                csrf=secrets.token_urlsafe(32),
                expires=now + TTL,
                sso=federated,
            )
        response.set_cookie(cookie, token, httponly=True, samesite="Strict", max_age=TTL)
        return response

    @app.get("/auth/login")
    def start_oidc():
        if provider is None:
            abort(404)
        try:
            url, browser = provider.begin()
        except (OSError, ValueError):
            return redirect("/?sso=unavailable")
        resp = redirect(url)
        resp.set_cookie(
            "socl_oidc", browser, httponly=True, samesite="Lax", max_age=300, path="/auth/callback"
        )
        return resp

    @app.get("/auth/callback")
    def finish_oidc():
        if provider is None:
            abort(404)
        try:
            name, account = provider.finish(request.args, request.cookies.get("socl_oidc", ""))
            if (
                not isinstance(name, str)
                or not ACCOUNT.fullmatch(name)
                or (name.startswith("ensayo-") and scenario.lower() != "etapa4")
            ):
                raise oidc.Denied()
        except oidc.Denied:
            failure = "denied"
        except OSError:
            failure = "unavailable"
        except ValueError:
            failure = "error"
        else:
            actor = "sso/" + name
            audit("ACCESO", f"Keycloak · {account.role}", actor)
            resp = begin_session(actor, account.role, redirect("/"), account)
            resp.delete_cookie("socl_oidc", path="/auth/callback")
            return resp
        audit("ACCESO FALLIDO", "OIDC · " + failure, "sso", "warn")
        resp = redirect("/?sso=" + failure)
        resp.delete_cookie("socl_oidc", path="/auth/callback")
        return resp

    @app.post("/api/login")
    def login():
        name, password = g.data.get("name"), g.data.get("password")
        if not isinstance(name, str) or not ACCOUNT.fullmatch(name):
            name = "?"
        if not isinstance(password, str) or len(password) > 256:
            password = ""
        with gate:
            now = monotonic()
            while failures and failures[0] <= now - 60:
                failures.popleft()
            if len(failures) >= 5:
                return jsonify(error="Demasiados intentos. Reintentá en un minuto."), 429
            record = store.account(name)
            if provider and provider.reserved(name):
                record = None
            try:
                PASSWORD.verify(record[1] if record else dummy, password)
                ok = bool(record)
            except VerificationError:
                ok = False
            if not ok:
                failures.append(now)
                audit("ACCESO FALLIDO", "Credenciales rechazadas", name, "warn")
                return jsonify(error="Usuario o contraseña incorrectos."), 401
            audit("ACCESO", f"Sesión local de {record[0]}", name)
        return begin_session(name, record[0], jsonify(ok=True))

    @app.post("/api/logout")
    def logout():
        with gate:
            sessions.pop(request.cookies.get(cookie), None)
        central = None
        if g.user.get("sso"):
            try:
                g.user["sso"].logout()
                central = True
            except (OSError, ValueError):
                central = False
                audit(
                    "SALIDA",
                    "Sesión local cerrada. No se confirmó el cierre central.",
                    g.user["name"],
                    "warn",
                )
            else:
                audit("SALIDA", "Sesión OIDC cerrada", g.user["name"])
        else:
            audit("SALIDA", "Sesión cerrada", g.user["name"])
        resp = jsonify(ok=True, central=central) if central is not None else jsonify(ok=True)
        resp.delete_cookie(cookie)
        return resp

    @app.get("/api/state")
    def state():
        with store.lock:
            status = mission.view()
            segment = mission.segment
            if segment:
                status["segment"] = dict(
                    run_id=segment.run_id,
                    step=segment.step,
                    alive={k: worker.is_alive() for k, worker in segment.workers.items()},
                )
            pages = store.db.execute("PRAGMA page_count").fetchone()[0]
            size = store.db.execute("PRAGMA page_size").fetchone()[0]
        health = dict(
            free_bytes=shutil.disk_usage(STATIC).free,
            db_bytes=pages * size,
            uptime=max(0, int(monotonic() - started)),
            clock_alive=bool(mission.thread and mission.thread.is_alive()),
        )
        return jsonify(
            **status,
            scenario=scenario,
            health=health,
            user={k: g.user[k] for k in ("name", "role", "csrf")},
        )

    @app.get("/api/integrations")
    def integrations():
        origin = archive_ref(store, scenario) if scenario.lower() == "etapa4" else None
        result = integration_status(origin, mission.run_id)
        available = (NPM / "openmct" / "dist" / "openmct.js").is_file()
        with gate:
            result["mct"] = dict(available=available, **g.user.get("mct", {}))
        return jsonify(result)

    @app.get("/api/latest")
    def latest():
        with store.lock:
            s = store.read()
        if request.args.get("client") == "openmct":
            with gate:
                g.user["mct"] = dict(received_at=int(time() * 1000), last_seq=s["tm"]["seq"])
        return jsonify(tm=s["tm"], now=s["epoch"] + s["t"] * 1000)

    @app.get("/api/history")
    def history():
        try:
            start = int(request.args.get("start", 0))
            end = int(request.args.get("end", 2**63 - 1))
        except ValueError:
            return jsonify(error="Intervalo UTC inválido."), 400
        if not 0 <= start <= end < 2**63:
            return jsonify(error="Intervalo UTC inválido."), 400
        rows = store.rows("tm", 20001, start, end)
        return jsonify(rows=rows[:20000][::-1], truncated=len(rows) > 20000)

    @app.get("/api/events")
    def events():
        return jsonify(rows=store.rows("events", 2000))

    @app.post("/api/action")
    def action():
        code = g.data.get("code")
        if not isinstance(code, str) or not re.fullmatch(r"[A-Z0-9_]{2,24}", code):
            code = "INVALID"
        try:
            rev = mission.action(g.user["name"], g.user["role"], code, g.data.get("rev"))
        except SegmentFault:
            return jsonify(error=mission.fault), 503
        except Rejected as exc:
            return jsonify(error=str(exc)), 409 if g.user["role"] == "operador" else 403
        return jsonify(rev=rev)

    return app
