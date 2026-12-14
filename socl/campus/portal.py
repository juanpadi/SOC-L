"""Rutas de formación. Ninguna invoca el lanzador ni recibe rutas o comandos de sistema."""

from pathlib import Path

from flask import Response, abort, g, jsonify, request, send_from_directory

from socl.avanzado.archivo import ROOT, check
from socl.avanzado.web import HERE

from .programas import CAPTURAS
from .sesion import ADDRESS, origin

WEB = Path(__file__).parent / "web"
DOCS = {
    "operacion": "etapa8/operacion",
    "ingenieria": "etapa8/ingenieria",
    "seguridad": "etapa8/seguridad",
    "arranque": "etapa8/README",
    "identidad": "etapa9/identidad",
    "taller": "etapa9/tutoriales",
}


class Portal:
    def __init__(self, profile, *, validation=False):
        self.local = profile == "Essential"
        self.profile = profile
        self.directory = None
        self.host, self.port = ADDRESS[profile]
        self.origin = origin(profile)
        if validation:
            self.host, self.port = "127.0.0.10", 8766
            self.origin = "http://127.0.0.10:8766"

    def index(self):
        return send_from_directory(WEB, "hub.html")

    def close(self):
        if self.directory:
            self.directory.close()

    def register(self, app, access, control, issue, valid):
        if not self.local:
            from .permisos import registrar

            registrar(self, app, access, control)

        @app.get("/salud")
        def heartbeat():
            return jsonify(ok=True, local=self.local, instance=getattr(self, "instance", None))

        @app.get("/campus/<name>")
        def assets(name):
            if name not in {"hub.css", "hub.js", "academia.js", "vinculo.js"}:
                abort(404)
            return send_from_directory(WEB, name)

        @app.get("/meridiano")
        def mission():
            html = (HERE / "turno.html").read_text("utf8")
            html = html.replace(
                "</head>", '<script defer src="/campus/vinculo.js"></script></head>'
            ).replace(
                '<div class="push" id="who">',
                '<a class="primary" href="/">Hub</a><div class="push" id="who">',
            )
            return Response(html, mimetype="text/html")

        @app.post("/ingresar")
        def login():
            if (
                not self.local
                or request.headers.get("Origin") != self.origin
                or not request.is_json
            ):
                abort(403)
            data = request.get_json(silent=True)
            device = access.exchange(data.get("ticket")) if isinstance(data, dict) else None
            if device is None:
                access.audit("escritorio", "Ingreso local rechazado")
                abort(403)
            actor, roles = access.resolve(device.sub, device.role)
            return issue("Participante", device, actor, roles, jsonify(ok=True))

        @app.get("/api/manual/<name>")
        def doc(name):
            if name == "instructor" and "instructor" in g.roles:
                path = "etapa8/instructor"
            elif name in DOCS:
                path = DOCS[name]
            else:
                abort(404)
            return send_from_directory(ROOT / "docs", path + ".md", mimetype="text/plain")

        @app.get("/api/captura/<name>")
        def capture(name):
            if not name.endswith(".png"):
                abort(404)
            if name in CAPTURAS:
                return send_from_directory(ROOT / "docs/etapa9", CAPTURAS[name])
            return send_from_directory(ROOT / "docs/etapa8/academia/capturas", name)

        @app.get("/api/docente")
        def teacher():
            if "instructor" not in g.roles:
                abort(403)
            with control.lock:
                s = control.store.state
                values = s["ship"]
                return jsonify(
                    run=s["run"],
                    agenda=s["tasks"],
                    last=s["last"],
                    mode=values.get("mode"),
                    t=s["t"],
                    actual=control.reference(),
                    course=control.view(g.roles)["course"],
                )

        @app.post("/api/panel/<name>")
        def panel(name):
            if self.local or name not in ("zabbix", "wazuh"):
                abort(403)
            service = control.network.ground
            from .permisos import lectura

            role = lectura(g.roles, name, self.profile)
            if not role:
                abort(403)
            sid = g.session
            check(service.estado().get("interfaces", {}).get(name), "Panel aún no disponible.")
            url = service.abrir(name, g.actor, lambda: valid(sid, role))
            access.audit(g.actor, "Apertura oficial de " + name)
            return jsonify(url=url)
