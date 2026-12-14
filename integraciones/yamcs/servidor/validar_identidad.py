"""Ejercicio real con MFA, grupos y revocación sobre la instalación de Yamcs."""

import os
import secrets
import subprocess
import time
from contextlib import ExitStack
from tempfile import TemporaryDirectory

from integraciones.identidad import admin
from scripts.requisitos import checked_node

from . import BASE, HERE, ROOT, _safe, estado
from .identidad import EMERGENCIA


def revocar(uid):
    try:
        admin.request("POST", f"/users/{uid}/logout")
    except TimeoutError:
        # El cierre puede completarse después de vencer la solicitud al administrador.
        time.sleep(2)
    if admin.request("GET", f"/users/{uid}/sessions"):
        raise RuntimeError("Quedan sesiones de ensayo abiertas en Keycloak.")


def main():
    if not _safe(BASE / "oidc.key").is_file() or not estado()["connected"]:
        raise RuntimeError("Yamcs requiere la integración de identidad activa.")
    root = _safe(BASE / "ensayos")
    root.mkdir(parents=True, exist_ok=True)
    suffix = secrets.token_hex(3)
    reader, outsider = "ensayo-yamcs-" + suffix, "ensayo-sin-yamcs-" + suffix
    with ExitStack() as stack:
        temp = stack.enter_context(TemporaryDirectory(dir=root))
        env = {
            name: os.environ[name]
            for name in ("SystemRoot", "WINDIR", "PATH")
            if name in os.environ
        }
        for name in ("TEMP", "TMP", "TMPDIR", "HOME", "USERPROFILE", "LOCALAPPDATA", "APPDATA"):
            env[name] = temp
        env["PLAYWRIGHT_BROWSERS_PATH"] = str(ROOT / ".local/browsers")
        env["NODE_DISABLE_COMPILE_CACHE"] = "1"
        uid = admin.test_user(reader, ["yamcs-lectura"])
        stack.callback(admin.remove_test, reader)
        admin.test_user(outsider, ["socl-observador"])
        stack.callback(admin.remove_test, outsider)
        args = [checked_node(), HERE / "validar_identidad.cjs", EMERGENCIA, reader, outsider]
        with subprocess.Popen(
            args,
            cwd=ROOT,
            env=env,
            stdin=subprocess.PIPE,
            stdout=subprocess.PIPE,
            stderr=subprocess.DEVNULL,
            creationflags=subprocess.CREATE_NO_WINDOW,
        ) as process:
            try:
                if process.stdout.readline().strip() != b"revocar":
                    raise RuntimeError(
                        "Falló el ingreso de emergencia, MFA o autorización de Yamcs."
                    )
                revocar(uid)
                output, _ = process.communicate(b"ok\n", timeout=20)
                if process.returncode or output.strip() != b"correcto":
                    raise RuntimeError("Yamcs no confirmó el cierre de la sesión.")
            finally:
                if process.poll() is None:
                    process.terminate()
    print("Yamcs validado con MFA, Consulta, 0 mandos, 401 sin grupo, revocación y acceso local.")


if __name__ == "__main__":
    main()
