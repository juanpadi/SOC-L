"""Dos prácticas de permisos o tres fichas IAM con libros e IdP privados."""

import argparse
import json
import os
import secrets
import shutil
import subprocess
import threading
import time
from contextlib import ExitStack, closing, contextmanager
from pathlib import Path
from unittest.mock import patch

from integraciones import identidad as kc
from integraciones.continuidad.custodia import ROOT, private
from integraciones.directorio.puesto import Puesto
from integraciones.identidad import admin, tema
from scripts.requisitos import checked_node
from socl import oidc
from socl.avanzado.__main__ import serve_http
from socl.avanzado.acceso import Access
from socl.avanzado.web import create
from socl.campus import alta
from socl.campus.portal import Portal
from socl.campus.practica import Basic
from socl.campus.programas import choose
from tests.temporales import TemporaryDirectory

HOST = "127.0.0.24"
APP = "127.0.0.23"
ORIGIN = f"http://{APP}:8768"


class Perfil(Access):
    def __init__(self, base):
        super().__init__(base / "acceso", campus=True)
        self.callback = ORIGIN + "/auth/callback"
        self.permissions = Access(base / "roles")

    def resolve(self, uid, role):
        return self.campus_roles(uid, role, self.permissions)


@contextmanager
def isolated(base, *, iam=False):
    """Sólo se comparten binarios, las claves de servicio se generan en memoria."""
    folder = private(base / "proveedor")
    home = folder / kc.KC.name
    for name in ("conf", "lib", "providers"):
        shutil.copytree(kc.safe(kc.KC / name), home / name)
    (home / "themes").mkdir()
    (folder / "classes").mkdir()
    (folder / "tmp").mkdir()
    shutil.copyfile(
        kc.safe(kc.BASE / "classes/Proveedor.class"), folder / "classes/Proveedor.class"
    )
    args = kc._java()
    cmd = [args[0], *[s.replace(str(kc.BASE), str(folder)) for s in args[1:]]]
    if (home / "data").exists():
        raise ValueError("Se esperaba una instancia vacía.")
    (folder / "bootstrap.key").touch()
    url = "http://" + HOST + ":18082"
    keys = {"bootstrap": secrets.token_urlsafe(36)}

    def secret(name, *, create=False):
        if create:
            keys.setdefault(name, secrets.token_urlsafe(36))
        return keys[name]

    with (
        patch.multiple(
            kc, BASE=folder, KC=home, HOST=HOST, URL=url, _java=lambda: cmd, secret=secret
        ),
        patch.multiple(admin, BASE=folder, HOST=HOST, secret=secret),
        patch.object(tema, "KC", home),
        patch.multiple(oidc, HOST=HOST, ISSUER=url + "/realms/socl"),
    ):
        ready = threading.Event()
        end = folder / "fin"
        thread = threading.Thread(target=kc.run, args=(ready.set, end))
        thread.start()
        try:
            if not ready.wait(95):
                raise RuntimeError("Proveedor descartable sin respuesta.")
            admin.setup()
            # Límite corto para probar el refresh real y la denegación por expiración.
            admin.request(
                "PUT",
                "",
                dict(
                    accessTokenLifespan=42,
                    eventsEnabled=True,
                    enabledEventTypes=[
                        "LOGIN",
                        "LOGOUT",
                        "REFRESH_TOKEN",
                        "REFRESH_TOKEN_ERROR",
                        "UPDATE_TOTP",
                        "CODE_TO_TOKEN",
                    ],
                ),
            )
            if admin.request("GET", "")["accessTokenLifespan"] != 42:
                raise RuntimeError("Duración de token sin confirmar.")
            access = Perfil(base)
            access.configure()
            identities = {}
            for name, role in [
                ("ensayo-seg", "security"),
                ("ensayo-ops", "instructor" if iam else "controller"),
            ]:
                pwd = secrets.token_urlsafe(28)
                uid = admin.create(name, ["socl-operador"], pwd)
                access.permissions.assign(uid, [role])
                identities[name] = pwd
            yield identities
        finally:
            end.touch()
            thread.join(40)
            if thread.is_alive():
                raise RuntimeError("Cierre de Keycloak sin confirmar.")


@contextmanager
def practice(base, index, directory, *, iam=False):
    with ExitStack() as stack:
        ctl = stack.enter_context(closing(Basic(base / f"libro-{index}")))
        profile = "Cyber Range" if directory else "Operations"
        course = "GUARDIA" if iam else ("NOM" if index == 1 else "TERM")
        ctl.prepare(choose(profile, course, "Individual" if iam else "Guiada", 0, 0))
        portal = Portal(profile)
        portal.host, portal.port, portal.origin = APP, 8768, ORIGIN
        stack.callback(portal.close)
        access = Perfil(base)
        app = create(ctl, access, validation=True, campus=portal)
        if directory:
            # Ensayo opcional del canal sin puentes de observabilidad.
            portal.directory = Puesto(None)
        ready, stop = threading.Event(), threading.Event()
        thread = threading.Thread(
            target=serve_http, args=(app, APP, 8768, stop, lambda: False, lambda _: ready.set())
        )
        thread.start()
        try:
            if not ready.wait(10):
                raise RuntimeError("Campus aislado sin respuesta.")
            yield ctl
        finally:
            stop.set()
            thread.join(30)
            if thread.is_alive():
                raise RuntimeError("Cierre de práctica sin confirmar.")


def run(directory=False, *, iam=False):
    started = time.monotonic()
    with TemporaryDirectory(dir=ROOT / ".local/tmp") as name:
        base = private(Path(name))
        with isolated(base, iam=iam) as users:
            print("Inicio de Keycloak", round(time.monotonic() - started, 2), "s", flush=True)
            access = Perfil(base)
            participant = "aula-ensayo"
            pending = None if iam else alta.solicitar(access, participant, "alta")
            cmd = [checked_node(), str(Path(__file__).with_suffix(".cjs"))]
            with subprocess.Popen(
                cmd,
                stdin=subprocess.PIPE,
                stdout=subprocess.PIPE,
                stderr=subprocess.DEVNULL,
                creationflags=subprocess.CREATE_NO_WINDOW,
                cwd=ROOT,
                env=os.environ.copy(),
            ) as process:
                try:
                    books = set()
                    for index in range(1, 4 if iam else 3):
                        with practice(
                            base, index, iam or (directory and index == 2), iam=iam
                        ) as ctl:
                            data = dict(index=index, domain=directory, iam=iam)
                            if index == 1:
                                data["users"] = users
                            process.stdin.write((json.dumps(data) + "\n").encode())
                            process.stdin.flush()
                            while True:
                                raw = process.stdout.readline(4096)
                                if not raw:
                                    raise RuntimeError("Sin resultado del navegador.")
                                info = json.loads(raw)
                                print(info, flush=True)
                                if info.get("pedido"):
                                    if iam:
                                        raise RuntimeError("No corresponde una inscripción.")
                                    key = alta.aplicar(access, pending)
                                    if not key or alta.pendiente(access):
                                        raise RuntimeError("Alta o recuperación incompleta.")
                                    user = admin.find(participant)
                                    if access.resolve(user["id"], "turno")[1] != ["observer"]:
                                        raise RuntimeError("Falta la restricción inicial.")
                                    if info["pedido"] == "alta":
                                        pending = alta.solicitar(
                                            access, participant, "recuperación"
                                        )
                                    process.stdin.write(b'{"confirmed":true}\n')
                                    process.stdin.flush()
                                    del key
                                if info.get("error"):
                                    raise RuntimeError("Recorrido interrumpido.")
                                if info.get("fin") == index:
                                    break
                            if iam:
                                with ctl.lock:
                                    state = ctl.store.state
                                    report = state["handover"]
                                    review = state["course"]["review"]
                                    if not (
                                        state["closed"]
                                        and state["run"] not in books
                                        and report["run"] == state["run"]
                                        and len(report["records"]) == 3
                                        and report["records"] == state["course"]["records"]
                                        and review["by"] != report["by"]
                                        and len(review["marks"]) == 12
                                    ):
                                        raise RuntimeError("Cierre de ficha IAM incompleto.")
                                    books.add(state["run"])
                    if process.wait(20):
                        raise RuntimeError("Chromium no finalizó correctamente.")
                    events = admin.request("GET", "/events?type=REFRESH_TOKEN&max=150")
                    renewals = sum(row.get("clientId") == "socl-campus" for row in events)
                    if not renewals:
                        raise RuntimeError("Sin evento de renovación en el proveedor.")
                    print("Renovaciones reales", renewals, flush=True)
                finally:
                    if process.poll() is None:
                        process.stdin.close()
                        process.wait(30)
    print("Tiempo total", round(time.monotonic() - started, 2), "s")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument(
        "--directorio", action="store_true", help="Incluye la prueba breve del dominio."
    )
    mode.add_argument(
        "--iam", action="store_true", help="Tres dominios, entregas y evaluaciones independientes."
    )
    args = parser.parse_args()
    run(args.directorio, iam=args.iam)
