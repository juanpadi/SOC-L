"""Centro integrado. La terminal de ingeniería sólo existe en el proceso de aula."""

import argparse
import json
import os
import secrets
import sqlite3
import sys
import threading
from contextlib import closing, contextmanager

from integraciones.continuidad.custodia import private
from socl.__main__ import exclusive
from socl.avanzado.__main__ import serve
from socl.avanzado.acceso import ORIGIN, Access
from socl.avanzado.archivo import BASE, ROOT, canon, check, secure, wall

from .red import Red
from .turno import Turno

HOME = ROOT / ".local/etapa7"
STATUS = HOME / "puesto.json"


def _status():
    path = secure(STATUS)
    if path.is_file():
        item = json.loads(path.read_bytes())
        if 0 <= wall() - item["time"] < 20000:
            return item
    return {"status": "Sin pulso del centro integrado."}


def _record(network, control, stop):
    while not stop.is_set():
        state = control.store.state
        if state is not None:
            data = network.status(state, control.store.total)
            record = dict(
                time=wall(),
                pid=os.getpid(),
                url=ORIGIN,
                run=state["run"],
                tm=state["last"]["seq"],
                t=state["t"],
                interactive=network.interactive,
                age=data["age"],
                backlog=data["backlog"],
                services={k: v for k, v in data["services"].items() if k != "keycloak"},
            )
            tmp = secure(HOME / (secrets.token_hex(6) + ".tmp"))
            try:
                with tmp.open("xb") as f:
                    f.write(canon(record))
                tmp.replace(secure(STATUS))
            except OSError:
                tmp.unlink(missing_ok=True)
        stop.wait(2)


@contextmanager
def connected(access, tierra, yamcs, *, validation=False, interactive=False):
    net = Red(tierra, yamcs, access, validation=validation, interactive=interactive)
    with closing(Turno(access.folder / "operacion", net, validation=validation)) as control:
        try:
            net.start(control)
            yield control
        finally:
            net.close()


def launch(args):
    from integraciones.tierra.recepcion import estacion
    from integraciones.yamcs.avanzado import Centro

    access = Access()
    access.key()
    interactive = args.action == "aula"
    check(not interactive or sys.stdin.isatty(), "Usá una terminal privada.")
    folder = private(BASE / "operacion")
    with exclusive(folder):
        server = Centro(validation=False)
        print("Comprobando el proveedor, el archivo y la estación Linux de recepción.", flush=True)
        check((server.home / "cliente.dpapi").is_file(), "Ejecutá primero Centro7.cmd configurar.")
        access.provider()._post("token/introspect", token="sin-sesion")
        with (
            estacion(copia=args.copia, atendida=interactive) as tierra,
            connected(access, tierra, server, interactive=interactive) as ctrl,
        ):
            stop = threading.Event()
            writer = threading.Thread(target=_record, args=(ctrl.network, ctrl, stop), daemon=True)
            writer.start()
            try:
                if interactive:
                    worker = threading.Thread(target=serve, args=(ctrl, access), daemon=True)
                    worker.start()
                    try:
                        tierra.terminal(ejercicio=args.ejercicio)
                    finally:
                        if worker.is_alive():
                            secure(access.folder / "detener").touch()
                            worker.join(timeout=35)
                else:
                    serve(ctrl, access)
            finally:
                stop.set()
                writer.join(4)
                secure(STATUS).unlink(missing_ok=True)


def main():
    p = argparse.ArgumentParser(
        prog="scripts\\Centro7.cmd", description=__doc__, allow_abbrev=False
    )
    commands = p.add_subparsers(dest="action", required=True)
    for k in ("iniciar", "aula"):
        c = commands.add_parser(k)
        c.add_argument("--copia", default="cierre-01")
        if k == "aula":
            c.add_argument(
                "--ejercicio",
                choices=("libre", "servicio", "red", "integridad", "identidad"),
                default="libre",
            )
    for k in ("estado", "detener", "configurar"):
        commands.add_parser(k)
    for k in ("respaldar", "ensayar"):
        commands.add_parser(k).add_argument("nombre")
    args = p.parse_args()
    private(HOME)
    if args.action == "estado":
        print(json.dumps(_status(), ensure_ascii=False, indent=2))
    elif args.action in ("respaldar", "ensayar"):
        from .respaldo import backup, ensayo

        job = backup if args.action == "respaldar" else ensayo
        print(json.dumps(job(args.nombre), ensure_ascii=False, indent=2))
    elif args.action == "detener":
        status = _status()
        check("pid" in status, "Sin centro integrado confirmado. No se detuvo otro puesto.")
        check(not status["interactive"], "Cerrá el aula desde su terminal de ingeniería.")
        secure(BASE / "detener").touch()
        print("Cierre solicitado. Esperá la salida de los consumidores antes de reabrir.")
    elif args.action == "configurar":
        from integraciones.yamcs.avanzado import Centro

        Access().configure()
        Centro(validation=False).configurar()
        print("Clientes locales del puesto y de Yamcs comprobados.")
    else:
        launch(args)


if __name__ == "__main__":
    try:
        main()
    except (ValueError, RuntimeError, sqlite3.Error, OSError) as exc:
        sys.exit(f"Centro integrado detenido. {exc}")
