"""Validación contra las cinco aplicaciones oficiales y la sesión de SOCL."""

import argparse
import http.client
import json
import os
import secrets
import subprocess
import time
from contextlib import ExitStack

from integraciones.laboratorio import procesos
from integraciones.zabbix.probar_saml import limpiar
from scripts.requisitos import checked_node

from . import BASE, HERE, admin, ready


def run(mode):
    c = http.client.HTTPConnection("127.0.0.1", 8765, timeout=3)
    try:
        c.request("GET", "/api/context")
        if json.loads(c.getresponse().read()) != {"scenario": "etapa4", "sso": True}:
            raise ValueError("Se requiere el escenario etapa4 con Keycloak.")
    finally:
        c.close()
    with ExitStack() as stack:
        users = []
        ids = []
        groups = [["socl-operador", "yamcs-lectura", "zabbix-lectura", "wazuh-lectura"]]
        if mode == "centro":
            groups.extend([["socl-observador"], ["yamcs-lectura"]])
        for i, access in enumerate(groups):
            user = "ensayo-" + secrets.token_hex(6)
            uid = admin.test_user(user, access)
            users.append(user)
            ids.append(uid)
            stack.callback(admin.remove_test, user)
            if i == 0 and mode == "centro":
                stack.callback(limpiar, user)
        env = os.environ.copy()
        for name in ("TEMP", "TMP", "TMPDIR"):
            env[name] = str(BASE / "tmp")
        args = [checked_node(), HERE / "prueba.cjs", mode, *users]
        with subprocess.Popen(
            args,
            cwd=HERE.parents[1],
            env=env,
            stdin=subprocess.PIPE,
            stdout=subprocess.PIPE,
            stderr=subprocess.DEVNULL,
            creationflags=subprocess.CREATE_NO_WINDOW,
        ) as p:
            try:
                while True:
                    message = p.stdout.readline().strip().decode("ascii")
                    if message == "ok":
                        if p.wait(timeout=10) != 0:
                            raise RuntimeError("Falló el cierre del navegador.")
                        break
                    if message == "revocar" and mode == "centro":
                        from integraciones.yamcs.servidor.validar_identidad import revocar

                        revocar(ids[0])
                        print(
                            "Una autenticación MFA en SOCL, Open MCT, Yamcs, Zabbix y Wazuh.",
                            flush=True,
                        )
                    elif message == "baja" and mode == "centro":
                        admin.request("PUT", "/users/" + ids[1], {"enabled": False})
                    elif message == "parar" and mode == "caida" and procesos.running("identidad"):
                        procesos.stop("identidad")
                        stopped = time.monotonic()
                        if ready():
                            raise RuntimeError("El proveedor sigue activo.")
                        print("Keycloak detenido.", flush=True)
                    elif message == "reanudar" and mode == "caida":
                        time.sleep(max(0, 58 - (time.monotonic() - stopped)))
                        procesos.start("identidad")
                    else:
                        raise RuntimeError("No se validó la fase " + message[:32])
                    p.stdin.write(b"ok\n")
                    p.stdin.flush()
            finally:
                if p.poll() is None:
                    p.terminate()
                if mode == "caida" and not procesos.running("identidad"):
                    procesos.start("identidad")
    print("Ensayo confirmado y usuarios temporales retirados ·", mode)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("modo", choices=["centro", "caida", "expiracion"])
    run(parser.parse_args().modo)
