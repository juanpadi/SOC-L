"""Lanzador local para comparar las tres vistas de Austral con una sola misión efímera."""

import argparse
import secrets
import socket
import sys
from contextlib import closing
from pathlib import Path
from tempfile import TemporaryDirectory

from flask import abort, redirect, send_from_directory
from waitress import create_server

from socl.archive import Archive
from socl.mission import Mission
from socl.ubicacion import en_unidad_local
from socl.web import PASSWORD, make_app

HERE = Path(__file__).resolve().parent
HOST = "127.0.0.1"
UI_EXTENSIONS = {".html", ".css", ".js", ".svg", ".woff2", ".png"}


def _asset(folder, name, allowed):
    """Limitar cada colección a archivos regulares dentro de su propia carpeta."""
    if "\\" in name or ":" in name or "\x00" in name or Path(name).suffix.lower() not in allowed:
        abort(404)
    path = HERE / folder
    if path.is_symlink() or path.is_junction():
        abort(404)
    for part in name.split("/"):
        if not part or part.endswith((" ", ".")) or Path(part).is_reserved():
            abort(404)
        path /= part
        if path.is_symlink() or path.is_junction():
            abort(404)
    if not path.is_file() or path.stat().st_nlink != 1:
        abort(404)
    return send_from_directory(HERE / folder, name)


def make_preview(mission, port):
    """Añade las vistas a la app de SOCL sin cambiar las APIs ni sus controles."""
    app = make_app(mission, port, scenario="austral")

    def landing():
        return redirect("/austral/revision.html", code=302)

    app.view_functions["console"] = landing

    @app.get("/austral/revision.html")
    def review():
        return _asset("", "revision.html", {".html"})

    @app.get("/a")
    @app.get("/b")
    @app.get("/c")
    def variant():
        return _asset("", "index.html", {".html"})

    @app.get("/austral/ui/<path:name>")
    def interface(name):
        return _asset("ui", name, UI_EXTENSIONS)

    @app.get("/austral/capturas/<path:name>")
    def screenshot(name):
        return _asset("capturas", name, {".png"})

    return app


def main(argv=None):
    parser = argparse.ArgumentParser(
        prog="Austral.cmd", description="Revisión visual local con una misión descartable."
    )
    parser.add_argument("--port", type=int, default=8787, help="Puerto local, por defecto 8787.")
    args = parser.parse_args(argv)
    if not 0 <= args.port <= 65535:
        parser.error("Puerto fuera de rango.")
    if not sys.stdout.isatty():
        parser.error("Abrí Austral.cmd en una terminal para ver la contraseña temporal.")

    tmp = HERE.parent / ".local" / "tmp"
    if not en_unidad_local(tmp) or tmp.resolve() != tmp:
        sys.exit(
            "Austral necesita una carpeta temporal del proyecto en la unidad del proyecto, sin enlaces."
        )
    tmp.mkdir(parents=True, exist_ok=True)
    with socket.socket() as sock:
        sock.bind((HOST, args.port))
        port = sock.getsockname()[1]
        with (
            TemporaryDirectory(dir=tmp, prefix="austral-") as directory,
            closing(Mission(Archive(Path(directory)))) as mission,
        ):
            password = secrets.token_urlsafe(18)
            mission.store.set_account("operador", "operador", PASSWORD.hash(password))
            server = create_server(
                make_preview(mission, port),
                sockets=[sock],
                threads=4,
                max_request_body_size=4096,
                max_request_header_size=16384,
                expose_tracebacks=False,
                asyncore_loop_timeout=0.2,
            )
            try:
                mission.start()
                print(f"Austral · Abrí http://{HOST}:{port}/")
                print("Ingresá como operador con esta contraseña temporal")
                print(password)
                print("Usá Ctrl+C para cerrar y descartar esta misión de revisión.", flush=True)
                server.run()
            finally:
                server.task_dispatcher.shutdown()
                server.close()


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print("Revisión cerrada.")
    except OSError as exc:
        sys.exit(f"No se pudo abrir la revisión local de Austral. {exc}")
