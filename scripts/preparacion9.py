"""Ejecutar manualmente con la copia fría de aula y el Campus instalado, sin otros ensayos."""

import argparse
import functools
import json
import os
import secrets
import socket
import subprocess
import sys
import threading
import time
import traceback
from contextlib import ExitStack, closing
from unittest.mock import patch

from integraciones.continuidad import ensayo, paquete
from integraciones.continuidad.custodia import private
from integraciones.identidad import admin
from integraciones.tierra import portal
from integraciones.yamcs import avanzado
from scripts import aceptacion6 as base
from scripts import aceptacion7 as turn
from scripts.entrada9 import counters
from scripts.requisitos import checked_node
from socl.avanzado import web
from socl.avanzado.acceso import Access
from socl.avanzado.archivo import ROOT, Ledger, check
from socl.campus import __main__ as supervisor
from socl.campus import escritorio, inicio, reserva, sesion

# Puentes exclusivos del intérprete de ensayo. Jamás reservar los del Campus personal.
BRIDGES = {"zabbix": ("127.0.0.53", 18083), "wazuh": ("127.0.0.54", 18444)}


class Worker:
    """Mismo supervisor en un hilo para restringir todas sus conexiones a la copia."""

    def __init__(self, args):
        self.returncode = None
        self.thread = threading.Thread(target=self.run, args=(args,))
        self.thread.start()

    def run(self, args):
        try:
            # Acortar el plazo sólo para la última reserva del guion de Operations.
            ttl = 4 if args[0] == "preparar" and "NOM" in args else reserva.LIFETIME
            with (
                patch.object(sys, "argv", ["socl.campus", *args]),
                patch.object(reserva, "LIFETIME", ttl),
            ):
                supervisor.main()
            self.returncode = 0
        except BaseException:
            traceback.print_exc()
            self.returncode = 1

    def poll(self):
        return self.returncode if not self.thread.is_alive() else None


def exercise(access, user, dest, mode):
    with ExitStack() as stack:
        patch_in = stack.enter_context
        phases = []
        clock = time.monotonic()
        original = supervisor.save

        def record(path, value):
            original(path, value)
            if path.name == "pulso.local":
                stamp = (value["state"], value["phase"])
                if not phases or tuple(phases[-1][1:]) != stamp:
                    phases.append([round(time.monotonic() - clock, 3), *stamp])

        patch_in(patch.object(supervisor, "save", record))
        patch_in(patch.object(portal, "ADDRESSES", BRIDGES))
        origin = (turn.HOST, turn.PORT)
        patch_in(patch.dict(sesion.ADDRESS, {"Operations": origin, "Cyber Range": origin}))
        patch_in(patch.object(supervisor, "Federated", lambda: access))
        new_center = avanzado.Centro
        patch_in(patch.object(avanzado, "Centro", lambda campus: new_center(validation=True)))
        for module, name in ((supervisor, "Red"), (supervisor, "Integrated"), (web, "create")):
            patch_in(
                patch.object(
                    module, name, functools.partial(getattr(module, name), validation=True)
                )
            )
        patch_in(patch.object(escritorio, "spawn", Worker))
        server = patch_in(inicio.Server())
        thread = threading.Thread(target=server.listen, daemon=True)
        thread.start()
        check(server.desk.read()["professional"], "Faltan componentes instalados.")
        seen = set()
        with subprocess.Popen(
            [checked_node(), "scripts/preparacion9.cjs", user, str(dest), mode],
            cwd=ROOT,
            stdin=subprocess.PIPE,
            text=True,
        ) as browser:
            try:
                browser.stdin.write(server.url())
                browser.stdin.close()
                until = time.monotonic() + 640
                while browser.poll() is None:
                    check(time.monotonic() < until, "Tiempo máximo del ensayo.")
                    state = sesion.info()
                    if state.get("state") == "preparado":
                        check(not sesion.folder(state["key"]).exists(), "Libro anticipado.")
                        seen.add(state["sid"])
                    time.sleep(0.07)
                check(
                    browser.returncode == 0 and len(seen) == (1 if mode == "cyber" else 3),
                    "Fallo de preparación desde Chromium.",
                )
            finally:
                if browser.poll() is None:
                    browser.kill()
                server.desk.done = True
                thread.join(5)
                job = server.desk.job
                if job and job.poll() is None:
                    if sesion.info():
                        sesion.cancel()
                    job.thread.join(180)
                    check(job.poll() is not None, "El supervisor no terminó.")
    with (dest / "fases.json").open("x", encoding="utf8") as stream:
        json.dump(phases, stream, ensure_ascii=False, indent=2)
    runs = set()
    codes = set()
    for path in (sesion.BASE / "libros").iterdir():
        check((path / "turno.sqlite").is_file(), "Carpeta vacía.")
        with closing(Ledger(path)) as ledger:
            ledger.verify()
            check(ledger.run not in runs and ledger.total == 1, "Libro o secuencia compartida.")
            runs.add(ledger.run)
            codes.add(ledger.state["course"]["spec"]["code"])
    expected = {"GUARDIA", "TERM"} if mode == "operations" else {"CYB-01"}
    check(codes == expected and len(runs) == len(expected), "Selección incorrecta.")
    last = sesion.read(sesion.BASE / "ultimo.local")
    check(
        last["key"] in {f.name for f in (sesion.BASE / "libros").iterdir()},
        "Puntero de reanudación perdido.",
    )
    if mode == "operations":
        check(
            sesion.info(False)["state"] == "cerrado"
            and not (sesion.BASE / "comenzar.local").exists(),
            "Señal residual al vencer.",
        )
    print("Libros distintos e íntegros", sorted(codes))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--cyber", action="store_true")
    args = parser.parse_args()
    for target in [
        (turn.HOST, turn.PORT),
        ("127.0.0.9", 18090),
        ("127.0.0.5", 18082),
        *BRIDGES.values(),
    ]:
        with socket.socket() as sock:
            sock.bind(target)
    dest = private(ROOT / ".local/etapa9/preparacion" / secrets.token_hex(8))
    print("Ensayo", dest.name, flush=True)
    with paquete.temp() as work:
        restore = work / "copia"
        meta = paquete.open_backup(paquete.named("copias", "cierre-01"), restore)["metadata"]
        check(meta["kind"] == "fria" and meta["keycloak"] == ensayo.KC, "Copia no compatible.")
        folder = private(work / "campus")
        with (
            turn.isolated(restore),
            patch.object(sesion, "BASE", folder),
            patch.object(supervisor, "BASE", folder),
            patch.dict(os.environ, SOCL_VALIDACION_ESSENTIAL=dest.name),
        ):
            check(admin.HOST == "127.0.0.5", "Emisor no autorizado.")
            access = Access(work / "turno")
            access.configure()
            avanzado.Centro(validation=True).configurar()
            with base._accounts(access) as names:
                exercise(access, names[0], dest, "cyber" if args.cyber else "operations")
            check(
                not any(admin.find(n) or admin._test_path(n).exists() for n in names),
                "Cuentas residuales.",
            )
    counters()


if __name__ == "__main__":
    main()
