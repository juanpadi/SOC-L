"""Meridiano en una sesión OIDC propia. No hay una ruta local de elevación de rol."""

import json
import secrets
import sqlite3
import threading
import time
from pathlib import Path
from time import monotonic

from flask import Flask, Response, abort, g, jsonify, redirect, request, send_from_directory

from integraciones.ingenieria import registrar
from socl.web import ACCOUNT, ASSETS, NPM

from .acceso import HOST, ORIGIN
from .archivo import Corrupt, Forbidden, Invalid
from .control import ground_result
from .diccionario import COMANDOS, PARAMETROS
from .reglas import PROCEDURES

HERE = Path(__file__).parent
UI = HERE.parent / "ui"
SESSION = "turno6"


def create(control, access, *, validation=False, campus=None):
    app = Flask(__name__, static_folder=None)
    app.config.update(TRUSTED_HOSTS=[campus.host if campus else HOST], MAX_CONTENT_LENGTH=16384)
    provider = access.provider()
    network = getattr(control, "network", None)
    sessions = {}
    lock = threading.Lock()

    @app.errorhandler(Invalid)
    def rejected(exc):
        return jsonify(error=str(exc)), 403 if isinstance(exc, Forbidden) else 409

    @app.errorhandler(Corrupt)
    @app.errorhandler(sqlite3.Error)
    @app.errorhandler(RuntimeError)
    def fail(exc):
        with lock:
            sessions.clear()
            if network:
                network.drop()
        return jsonify(
            error="Turno bloqueado por integridad o proceso. Revisá el archivo antes de continuar."
        ), 503

    @app.before_request
    def gate():
        origin = campus.origin if campus else ORIGIN
        if request.host_url.rstrip("/") != origin or request.remote_addr not in (
            campus.host if campus else HOST,
            "127.0.0.1",
        ):
            abort(403)
        if campus and campus.local and request.path == "/api/ingenieria/yamcs":
            return jsonify(error="Para usar Yamcs, iniciá el perfil Operations."), 403
        if request.path.startswith("/api/") or request.path == "/mct6":
            session = request.cookies.get(SESSION, "")
            with lock:
                pair = sessions.get(session)
            if not pair:
                return jsonify(error="Ingresá con Keycloak."), 401
            try:
                name, account, expires, token = pair
                if monotonic() > expires:
                    raise ValueError()
                account.check()
                actor, roles = access.resolve(account.sub, account.role)
            except (OSError, ValueError, KeyError, TypeError):
                with lock:
                    sessions.pop(session, None)
                if network:
                    network.drop(session)
                access.audit("sso", "Sesión caduca, revocada o no verificable")
                return jsonify(error="Sesión no verificable."), 401
            if network:
                network.bind(session, account, expires, roles)
            g.session, g.actor, g.roles, g.name, g.csrf, g.account = (
                session,
                actor,
                roles,
                name,
                token,
                account,
            )
            if request.method == "POST":
                if (
                    request.headers.get("Origin") != origin
                    or not request.is_json
                    or not secrets.compare_digest(
                        request.headers.get("X-CSRF", "").encode(), token.encode()
                    )
                ):
                    access.audit(actor, "Rechazo de origen o CSRF")
                    return jsonify(error="Origen o token inválido."), 403
                g.body = request.get_json(silent=True)
                if type(g.body) is not dict:
                    abort(400)

    @app.after_request
    def policy(r):
        script = "'self'" + (" 'unsafe-eval'" if request.path == "/mct6" else "")
        r.headers.update(
            {
                "Content-Security-Policy": f"default-src 'none'; connect-src 'self'; script-src {script}; style-src 'self' 'unsafe-inline'; img-src 'self' data: blob:; font-src 'self' data:; worker-src 'self' blob:; base-uri 'none'; frame-ancestors 'none'; form-action 'self'",
                "Cache-Control": "no-store",
                "X-Content-Type-Options": "nosniff",
                "Referrer-Policy": "no-referrer",
                "Cross-Origin-Resource-Policy": "same-origin",
            }
        )
        return r

    @app.get("/auth/login")
    def start():
        if campus and campus.local:
            return redirect("/?acceso=escritorio")
        try:
            url, value = provider.begin()
            if campus:
                url += (
                    "&prompt=login&max_age=0" if request.args.get("mfa") == "1" else "&max_age=3600"
                )
        except (ValueError, OSError):
            return redirect("/?error=proveedor")
        resp = redirect(url)
        resp.set_cookie(
            "turno_login", value, httponly=True, samesite="Lax", max_age=300, path="/auth/callback"
        )
        return resp

    @app.get("/auth/callback")
    def finish():
        if campus and campus.local:
            abort(404)
        try:
            name, account = provider.finish(request.args, request.cookies.get("turno_login", ""))
            if not ACCOUNT.fullmatch(name) or name.startswith("ensayo-") != validation:
                raise ValueError()
            actor, roles = access.resolve(account.sub, account.role)
        except (ValueError, OSError, KeyError, TypeError):
            access.audit("sso", "Ingreso denegado")
            return redirect("/?error=permiso")
        return issue(name, account, actor, roles, redirect("/"))

    def issue(name, account, actor, roles, resp):
        with lock:
            now = monotonic()
            for key in list(sessions):
                if sessions[key][2] <= now or key == request.cookies.get(SESSION):
                    del sessions[key]
                    if network:
                        network.drop(key)
            if len(sessions) >= 128:
                abort(429)
            token = secrets.token_urlsafe(32)
            if hasattr(account, "sid"):
                account.sid = token
            sessions[token] = (name, account, now + 3600, secrets.token_urlsafe(32))
            if network:
                network.bind(token, account, sessions[token][2], roles)
        access.audit(actor, "Ingreso local privado" if campus and campus.local else "Ingreso OIDC")
        resp.delete_cookie("turno_login", path="/auth/callback")
        resp.set_cookie(SESSION, token, httponly=True, samesite="Strict", max_age=3600)
        return resp

    @app.post("/api/logout")
    def logout():
        with lock:
            sessions.pop(g.session, None)
        if network:
            network.drop(g.session)
        access.audit(g.actor, "Salida local")
        done = True
        try:
            g.account.logout()
        except (ValueError, OSError):
            done = False
        resp = jsonify(ok=True, federated=done)
        resp.delete_cookie(SESSION)
        return resp

    @app.get("/")
    def index():
        if campus:
            return campus.index()
        return send_from_directory(HERE, "turno.html")

    if campus:

        def valid(sid, role):
            with lock:
                item = sessions.get(sid)
            if item is None or monotonic() >= item[2]:
                return False
            try:
                item[1].check()
                return role in access.resolve(item[1].sub, item[1].role)[1]
            except (OSError, ValueError, KeyError, TypeError):
                return False

        campus.register(app, access, control, issue, valid)

    @app.get("/puesto/<name>")
    def ui(name):
        if name in ("austral.js", "austral.css", "plex-sans.woff2"):
            return send_from_directory(UI, name)
        if name == "mono.woff2":
            return send_from_directory(UI.parent.parent / "austral/ui/fonts", "plex-mono.woff2")
        if name == "socl.svg":
            return send_from_directory(UI / "brand" if (UI / "brand" / name).exists() else UI, name)
        if name not in ("turno.css", "turno.js", "vector.css", "vector.js"):
            abort(404)
        return send_from_directory(HERE, name)

    @app.get("/openmct/<path:name>")
    def openmct(name):
        return send_from_directory(NPM / "openmct/dist", name)

    @app.get("/asset/<name>")
    def asset(name):
        if name not in ASSETS:
            abort(404)
        return send_from_directory(NPM, ASSETS[name])

    @app.get("/api/state")
    def view():
        state = control.view(g.roles)
        anchor = getattr(control, "visual_clock", None)
        phase = None
        if anchor and state["speed"] and anchor[:2] == (state["t"], state["speed"]):
            elapsed = time.monotonic() - anchor[3]
            if 0 <= elapsed <= 1:
                phase = min(4.999, anchor[2] + elapsed * anchor[1])
        return jsonify(
            **state,
            visual_phase=phase,
            user=g.name,
            actor=g.actor,
            csrf=g.csrf,
            validation=validation,
        )

    @app.get("/api/catalog")
    def catalog():
        return jsonify(commands=COMANDOS, parameters=PARAMETROS, procedures=PROCEDURES)

    @app.get("/api/ground")
    def evidence():
        if network or campus:
            return jsonify(result=None)
        return jsonify(result=ground_result(control.validation))

    @app.get("/api/history")
    def history():
        keys = request.args.get("keys", "EPS_SOC").split(",")
        if not 1 <= len(keys) <= 12 or not set(keys) <= PARAMETROS.keys():
            abort(400)
        result = control.engineering()
        return jsonify(
            run=result["run"],
            rows=[
                dict(
                    seq=r["seq"],
                    utc=r["utc"],
                    received=r["received"],
                    wall=r["wall"],
                    values={k: r["values"][k] for k in keys},
                    quality={k: r["quality"][k] for k in keys if k in r["quality"]},
                )
                for r in result["rows"]
            ],
        )

    @app.get("/api/product/<key>")
    def image(key):
        return Response(
            control.download(key),
            mimetype="image/png",
            headers={"Content-Disposition": f'inline; filename="{key}.png"'},
        )

    @app.get("/api/handover")
    def summary():
        report = control.view(g.roles)["handover"]
        if not report:
            abort(404)
        return Response(
            json.dumps(report, indent=2, ensure_ascii=False),
            mimetype="application/json",
            headers={"Content-Disposition": 'attachment; filename="relevo.json"'},
        )

    @app.post("/api/action")
    def action():
        op = g.body.get("operation")
        if g.body.get("action") == "range" and (
            op == "terminal" or (op in ("repair", "resume") and campus and not campus.local)
        ):
            if not campus or campus.local:
                abort(403)
            from socl.campus.permisos import mfa

            if not mfa(
                g.account,
                reciente=g.body.get("operation") != "terminal" or g.body.get("confirm") is True,
            ):
                access.audit(g.actor, "Consola sin autenticación vigente")
                return jsonify(
                    error="Renová la verificación con Keycloak para intervenir.", reauth=True
                ), 403
        result = control.execute(g.actor, g.roles, g.body.get("revision"), g.body)
        return jsonify(revision=result)

    if network:
        registrar(app, control.engineering, interval=control.interval)
    else:
        registrar(app, control.engineering)
    return app
