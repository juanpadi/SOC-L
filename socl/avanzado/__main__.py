"""Operación local del turno. Los permisos se asignan fuera de la interfaz web."""

import argparse
import json
import socket
import sqlite3
import sys
import threading
import time

from waitress import create_server, wasyncore
from waitress.task import ThreadedTaskDispatcher

from integraciones.continuidad.custodia import private
from integraciones.identidad import admin
from socl.__main__ import exclusive
from socl.web import ACCOUNT

from .acceso import HOST, PORT, Access, subject
from .archivo import BASE, Ledger, check, secure
from .control import Control
from .reglas import ROLES
from .web import create


def ticker(control, stop):
    last = time.monotonic()
    balance = 0
    previous = 0
    while not stop.wait(0.2):
        now = time.monotonic()
        rate = control.store.state["speed"]
        if previous != rate:
            balance = 0
            previous = rate
        elif rate:
            balance += min(2, now - last) * rate
            seconds = min(60, int(balance // 5) * 5)
            if seconds:
                try:
                    control.clock(seconds)
                except (ValueError, RuntimeError, OSError, sqlite3.Error):
                    print(
                        "Se detuvo el avance automático. Verificá procesos e integridad.",
                        flush=True,
                    )
                    stop.set()
                    return
                balance -= seconds
        # Solo para interpolar el visor entre dos pasos confirmados.
        control.visual_clock = (control.store.state["t"], rate, balance, now)
        last = now


def serve_http(app, host, port, stop, stopping, ready):
    """Un solo hilo posee y cierra el mapa de sockets, aun con keep-alive."""
    channels = {}
    pool = ThreadedTaskDispatcher()
    listener = socket.socket()
    try:
        if hasattr(socket, "SO_EXCLUSIVEADDRUSE"):
            listener.setsockopt(socket.SOL_SOCKET, socket.SO_EXCLUSIVEADDRUSE, 1)
        listener.bind((host, port))
        server = create_server(
            app,
            sockets=[listener],
            map=channels,
            _dispatcher=pool,
            asyncore_loop_timeout=0.2,
            channel_timeout=40,
            connection_limit=100,
            threads=6,
        )
        pool.set_thread_count(6)
        ready(server.effective_port)
        while not stop.is_set() and not stopping():
            wasyncore.loop(timeout=0.2, map=channels, count=1)
            if server not in channels.values():
                raise OSError("Se perdió la escucha del puesto.")
    finally:
        stop.set()
        pool.shutdown(timeout=25)
        wasyncore.close_all(map=channels)
        listener.close()


def serve(
    control, access, validation=False, *, endpoint=None, app=None, ready=None, external_stop=None
):
    host, port = endpoint or (HOST, PORT)
    if app is None:
        app = create(control, access, validation=validation)
    stop = external_stop or threading.Event()
    flag = secure(access.folder / "detener")
    flag.unlink(missing_ok=True)
    clock = threading.Thread(target=ticker, args=(control, stop), daemon=True)

    def started(number):
        clock.start()
        print(
            "Turno de validación" if validation else "Centro avanzado",
            f"http://{host}:{number}",
            flush=True,
        )
        if ready:
            ready()

    try:
        serve_http(app, host, port, stop, flag.exists, started)
    finally:
        stop.set()
        if clock.ident is not None:
            clock.join(timeout=15)
        flag.unlink(missing_ok=True)


def main():
    p = argparse.ArgumentParser(prog="scripts\\Turno.cmd", description=__doc__, allow_abbrev=False)
    cmds = p.add_subparsers(dest="action", required=True)
    for k in ("configurar", "iniciar", "detener", "verificar"):
        cmds.add_parser(k)
    r = cmds.add_parser(
        "asignar", help="Reemplazar la asignación de un usuario de Keycloak en este turno."
    )
    r.add_argument("usuario")
    r.add_argument("roles", nargs="+", choices=list(ROLES))
    b = cmds.add_parser(
        "respaldar", help="Crear una copia de continuidad del turno en la unidad del proyecto."
    )
    b.add_argument("nombre")
    args = p.parse_args()
    access = Access()
    folder = BASE / "operacion"
    if args.action == "configurar":
        access.configure()
        print("Cliente del turno registrado en el ámbito local.")
    elif args.action == "asignar":
        check(
            ACCOUNT.fullmatch(args.usuario)
            and not args.usuario.startswith(("ensayo-", "service-account-")),
            "Usuario no admisible.",
        )
        user = admin.find(args.usuario)
        check(user and user["enabled"], "Cuenta no encontrada o suspendida.")
        groups = admin.request("GET", "/users/" + user["id"] + "/groups")
        paths = {x["path"] for x in groups}
        scope = "turno" if paths == {"/socl-turno"} else "operador"
        check(
            scope == "turno"
            or (
                "/socl-operador" in paths
                and not paths.intersection({"/socl-turno", "/socl-observador"})
            ),
            "Se requiere una cuenta personal de turno o de operación.",
        )
        access.assign(user["id"], args.roles, scope=scope)
        print(subject(user["id"]), "·", ", ".join(ROLES[r] for r in args.roles))
    elif args.action == "respaldar":
        from .respaldo import backup

        print(backup(args.nombre))
    elif args.action == "verificar":
        check((folder / "turno.sqlite").exists(), "Sin turno previo.")
        store = Ledger(folder)
        try:
            print(
                json.dumps(
                    dict(
                        run=store.run,
                        revision=store.revision,
                        total=store.total,
                        mac=store.head.hex(),
                    )
                )
            )
        finally:
            store.close()
    elif args.action == "detener":
        secure(BASE / "detener").touch()
    else:
        access.key()
        with exclusive(private(folder)):
            control = Control(folder)
            try:
                serve(control, access)
            finally:
                control.close()


if __name__ == "__main__":
    try:
        main()
    except (ValueError, RuntimeError, OSError, sqlite3.Error) as error:
        sys.exit(f"Turno detenido. {error}")
