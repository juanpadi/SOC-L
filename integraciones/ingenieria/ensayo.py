"""Ensayo independiente de los lectores. Usa una nave nueva exclusivamente en memoria."""

import argparse
import json
import os
import secrets
import socket
import subprocess
import threading
from pathlib import Path
from tempfile import TemporaryDirectory
from time import perf_counter

from flask import Flask, abort, request, send_from_directory
from waitress import create_server

from scripts.requisitos import checked_node
from socl.avanzado import nave
from socl.ubicacion import en_unidad_local

from . import registrar, yamcs
from .perfil import check

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
TMP = ROOT / ".local/tmp"
EPOCH = 1797087600000


def termico():
    """Banco con contacto y sol fijos. El reloj civil de la referencia también es sintético."""
    state = nave.inicial()
    env = dict(sunlit=True, link=True, el=45, lat=0, lon=0, t=0, station="cor")
    rows = []
    args = {"heater": "BAT"}
    for n in range(51):
        if n == 4:
            nave.inyectar(state, "HEATER_STUCK")
        if n == 22:
            nave.ejecutar(state, "TCS_ISOLATE", args, env)
        if n:
            env["t"] = n * 5
            nave.paso(state, 5, env)
        utc = EPOCH + n * 5000
        rows.append(
            dict(
                seq=n + 1,
                utc=utc,
                received=utc + 250,
                wall=EPOCH - 100000 + n * 7,
                values=nave.telemetria(state, env),
                quality=nave.calidad(state, env),
            )
        )
    check(nave.verificar(rows[22]["values"], "TCS_ISOLATE", args), "Aislamiento sin confirmar.")
    return rows


def _test_app(token):
    app = Flask(__name__, static_folder=None)
    rows = termico()
    registrar(app, lambda: {"run": "termico-6", "now": rows[-1]["received"], "rows": rows})

    @app.before_request
    def private():
        if not secrets.compare_digest(request.headers.get("X-Ensayo", ""), token):
            abort(403)

    @app.after_request
    def protect(response):
        response.headers["Content-Security-Policy"] = (
            "default-src 'self'; connect-src 'self'; img-src 'self' data: blob:; "
            "script-src 'self' 'unsafe-eval'; style-src 'self' 'unsafe-inline'; "
            "font-src 'self' data:; worker-src 'self' blob:; object-src 'none'"
        )
        response.headers["Cache-Control"] = "no-store"
        return response

    @app.get("/openmct/<path:name>")
    def sdk(name):
        return send_from_directory(ROOT / "node_modules/openmct/dist", name)

    @app.get("/asset/mono.woff2")
    def mono():
        return send_from_directory(
            ROOT / "node_modules/@fontsource/ibm-plex-mono/files",
            "ibm-plex-mono-latin-500-normal.woff2",
        )

    return app


def _window():
    one = termico()[0]
    rows = []
    for i in range(2047):
        t = one["utc"] + i // 2 * 5000
        rows.append(dict(one, seq=16380 + i, utc=t, received=t + 250, wall=one["wall"] + i * 5))
    rows[2], rows[3] = rows[3], rows[2]
    rows.append(dict(rows[0], wall=rows[-1]["wall"] + 1, received=rows[-1]["received"]))
    started = perf_counter()
    report = yamcs(rows)
    report["elapsed_ms"] = round((perf_counter() - started) * 1000)
    check(
        all(report[k] == 1 for k in ("duplicates", "late", "out_of_order")),
        "Desorden no detectado.",
    )
    check(report["distinct"] == 2047 and not report["missing"], "Secuencias perdidas.")
    print(
        json.dumps(
            {
                k: v
                for k, v in report.items()
                if k not in ("last", "last_quality", "limits", "alarms")
            }
        )
    )


def main():
    check(en_unidad_local(ROOT) and TMP.resolve() == TMP, "Ensayo sólo en la unidad del proyecto.")
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--ventana", action="store_true", help="Probar el lote máximo en Yamcs sin navegador."
    )
    if parser.parse_args().ventana:
        return _window()
    token = secrets.token_hex(24)
    with TemporaryDirectory(dir=TMP, prefix="navegador6-") as temp, socket.socket() as sock:
        sock.bind(("127.0.0.1", 0))
        port = sock.getsockname()[1]
        server = create_server(_test_app(token), sockets=[sock], threads=6)
        thread = threading.Thread(target=server.run, daemon=True)
        thread.start()
        try:
            env = {
                k: os.environ[k]
                for k in ("SystemRoot", "WINDIR", "PATH", "COMSPEC")
                if k in os.environ
            }
            env.update(
                {
                    k: temp
                    for k in (
                        "TEMP",
                        "TMP",
                        "TMPDIR",
                        "USERPROFILE",
                        "HOME",
                        "APPDATA",
                        "LOCALAPPDATA",
                    )
                }
            )
            env.update(
                PLAYWRIGHT_BROWSERS_PATH=str(ROOT / ".local/browsers"),
                NODE_DISABLE_COMPILE_CACHE="1",
            )
            subprocess.run(
                [checked_node(), str(HERE / "ensayo.cjs")],
                cwd=temp,
                env=env,
                input=json.dumps(dict(port=port, token=token)),
                text=True,
                check=True,
                timeout=130,
            )
        finally:
            server.task_dispatcher.shutdown()
            server.trigger.pull_trigger(server.close)
            thread.join(3)
            check(not thread.is_alive(), "El ensayo no terminó.")


if __name__ == "__main__":
    main()
