"""Aceptación de turno contra una copia nueva del proveedor. No admite destinos externos."""

import argparse
import http.client
import os
import secrets
import socket
import subprocess
import sys
import threading
import time
from contextlib import ExitStack, closing, contextmanager
from pathlib import Path
from unittest.mock import patch
from urllib.parse import parse_qs, urlsplit

from integraciones.continuidad import ensayo, paquete
from integraciones.identidad import admin, cuentas
from scripts.requisitos import checked_node
from socl import oidc
from socl.avanzado.__main__ import serve
from socl.avanzado.acceso import CALLBACK, CLIENT, HOST, PORT, Access
from socl.avanzado.archivo import check, secure
from socl.avanzado.control import Control
from socl.ubicacion import en_unidad_local

ROOT = Path(__file__).resolve().parents[1]
COPY = "127.0.0.5"
ISSUER = "http://127.0.0.5:18082/realms/socl"
DESTINATIONS = {(COPY, 18082), (COPY, 19082), ("127.0.0.7", 8766)}


class _Local(http.client.HTTPConnection):
    """Límite adicional del cliente HTTP en este proceso, incluso ante errores de configuración."""

    def connect(self):
        check(
            (self.host, self.port) in DESTINATIONS and not self._tunnel_host,
            "Destino HTTP ajeno al ensayo.",
        )
        super().connect()


@contextmanager
def _sandbox(root):
    folder = root / "identidad"
    check(ensayo.IDP == COPY and (HOST, PORT) == ("127.0.0.7", 8766), "Orígenes inesperados.")
    check(
        folder.resolve() == folder and folder.is_relative_to(paquete.BASE),
        "Ruta de copia inválida.",
    )

    def credential(key):
        check(key == "gestion", "Sólo se admite el cliente de gestión de la copia.")
        return paquete.safe(folder / "gestion.key").read_text(encoding="ascii").strip()

    # El proveedor de continuidad usa su propio host fijo y la instalación
    # como fuente de bibliotecas. Sólo admin y el cliente OIDC cambian de emisor.
    with (
        patch.object(http.client, "HTTPConnection", _Local),
        patch.object(admin, "HOST", COPY),
        patch.object(admin, "secret", credential),
        patch.object(oidc, "HOST", COPY),
        patch.object(oidc, "ISSUER", ISSUER),
        ensayo._provider(root) as proof,
    ):
        check(proof["mfa"] and proof["events"], "Falta la validación del proveedor de ensayo.")
        yield


def _remove(name):
    try:
        admin.remove_test(name)
    finally:
        # Ante una parada inesperada del proveedor, la H2 se retira junto
        # con el directorio de ensayo. Retirar además el JSON creado por esta corrida.
        admin._test_path(name).unlink(missing_ok=True)


@contextmanager
def _accounts(access):
    functions = (
        ("op", "operador", None),
        ("dir", "turno", "director"),
        ("inst", "turno", "instructor"),
        ("obs", "observador", None),
        ("soc", "turno", "analyst"),
    )
    names = []
    with ExitStack() as cleanup:
        for label, role, specific in functions:
            name = f"ensayo-6{label}-{secrets.token_hex(5)}"
            uid = admin.test_user(name, [] if specific else ["socl-" + role])
            cleanup.callback(_remove, name)
            if specific:
                cuentas.link_shift(uid, cuentas.shift_group())
                access.assign(uid, [specific], scope=role)
            _, roles = access.resolve(uid, role)
            expected = (
                [specific]
                if specific
                else (
                    ["observer"]
                    if role == "observador"
                    else ["controller", "planner", "station", "engineer"]
                )
            )
            check(roles == expected, "Asignación de ensayo inesperada.")
            names.append(name)
        yield names


def _query(path):
    with closing(http.client.HTTPConnection(HOST, PORT, timeout=3)) as client:
        client.request("GET", path)
        response = client.getresponse()
        response.read()
        return response.status, response.getheader("Location", "")


def _ready(thread):
    end = time.monotonic() + 20
    while thread.is_alive() and time.monotonic() < end:
        try:
            status, _ = _query("/api/state")
            break
        except (OSError, http.client.HTTPException):
            time.sleep(0.15)
    else:
        raise RuntimeError("No inició el centro de validación.")
    check(
        thread.is_alive() and status == 401 and _query("/mct6")[0] == 401,
        "Las rutas del turno requieren sesión.",
    )
    code, location = _query("/auth/login")
    query = parse_qs(urlsplit(location).query)
    check(
        code == 302
        and location.startswith(ISSUER + "/protocol/openid-connect/auth?")
        and query.get("client_id") == [CLIENT]
        and query.get("redirect_uri") == [CALLBACK]
        and query.get("code_challenge_method") == ["S256"],
        "La redirección no corresponde al proveedor de ensayo.",
    )


@contextmanager
def _server(access):
    with closing(Control(access.folder / "operacion", validation=True)) as controller:
        thread = threading.Thread(
            target=serve, args=(controller, access), kwargs={"validation": True}, daemon=True
        )
        thread.start()
        try:
            _ready(thread)
            yield
            check(thread.is_alive(), "El centro se detuvo durante el ensayo.")
        finally:
            secure(access.folder / "detener").touch(exist_ok=True)
            thread.join(30)
            check(not thread.is_alive(), "No se pudo cerrar el servidor de validación.")
        controller.store.verify()


def _browser(names, work):
    script = ROOT / "scripts/turno6.cjs"
    check(script.resolve() == script and script.is_file(), "Falta scripts/turno6.cjs.")
    env = {k: os.environ[k] for k in ("SystemRoot", "WINDIR", "PATH", "COMSPEC") if k in os.environ}
    env.update(
        {
            k: str(work)
            for k in ("TEMP", "TMP", "TMPDIR", "USERPROFILE", "HOME", "APPDATA", "LOCALAPPDATA")
        }
    )
    env.update(
        PLAYWRIGHT_BROWSERS_PATH=str(ROOT / ".local/browsers"), NODE_DISABLE_COMPILE_CACHE="1"
    )
    subprocess.run(
        [checked_node(), str(script), *names],
        cwd=ROOT,
        env=env,
        check=True,
        timeout=1200,
        stdin=subprocess.DEVNULL,
    )


def main():
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    parser.add_argument(
        "--solo-configurar",
        action="store_true",
        help="Verificar copia, roles, servidor y redirección sin lanzar el navegador.",
    )
    parser.add_argument("--copia", default="cierre-01", help="Nombre de la copia fría local.")
    options = parser.parse_args()
    check(
        en_unidad_local(ROOT) and ROOT == paquete.BASE.parents[1],
        "Se requiere la instalación en la unidad del proyecto.",
    )
    for host, port in DESTINATIONS:
        with socket.socket() as probe:
            probe.bind((host, port))
    archive = paquete.named("copias", options.copia)
    print("Restaurando", options.copia, "en un directorio privado de ensayo.", flush=True)
    with paquete.temp() as work:
        root = work / "copia"
        index = paquete.open_backup(archive, root)
        meta = index["metadata"]
        check(
            meta["kind"] == "fria" and meta["keycloak"] == ensayo.KC,
            "Versión de copia incompatible.",
        )
        with _sandbox(root):
            access = Access(work / "turno")
            access.configure()
            with _accounts(access) as names, _server(access):
                print(
                    "Copia operativa, MFA requerido, cinco perfiles y redirección OIDC comprobadas.",
                    flush=True,
                )
                if not options.solo_configurar:
                    browser = work / "navegador"
                    browser.mkdir()
                    _browser(names, browser)
            check(
                all(not admin._test_path(n).exists() and not admin.find(n) for n in names),
                "Quedó una identidad de ensayo.",
            )
    print(
        "Turno cerrado. Identidades de validación y restauración descartable retiradas.", flush=True
    )


if __name__ == "__main__":
    try:
        main()
    except (ValueError, RuntimeError, OSError, subprocess.SubprocessError) as exc:
        sys.exit(f"Aceptación interrumpida. {exc}")
