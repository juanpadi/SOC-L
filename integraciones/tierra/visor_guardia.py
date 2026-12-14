"""Guardia real de más de 15 minutos, con dos lectores activos y dos ociosos."""

import argparse
import json
import subprocess
import threading
import time
from unittest.mock import patch

from scripts.requisitos import checked_node

from . import portal
from .ejercicio import require, stamp
from .entorno import HERE, ROOT, safe
from .recepcion import estacion
from .visor import environment

# Sólo en este intérprete de ensayo, sin compartir las cookies ni los puentes del turno.
PRIVATE = {"zabbix": ("127.0.0.31", 18083), "wazuh": ("127.0.0.32", 18444)}


def guard(copy):
    environment()
    with (
        patch.object(portal, "ADDRESSES", PRIVATE),
        estacion(copia=copy, atendida=False, profesional=True, cyber=True) as ground,
    ):
        valid = threading.Event()
        valid.set()
        report = {"at": stamp(), "run": ground.estado()["run_id"], "checks": [], "ok": False}
        target = safe(ground._dest / "guardia.json")
        print("Evidencia en", target.relative_to(ROOT), flush=True)

        def ticket(subject):
            return {tool: ground.abrir(tool, subject, valid.is_set) for tool in PRIVATE}

        begin = time.monotonic()
        try:
            require(ground.pantalla("alterar")["regla"] == "550", "Falta el cambio autorizado.")
            require(ground.preparar_wazuh()["ready"], "Falta Dashboard.")
            require(ground.pantalla("restaurar")["integra"], "Sin restauración confirmada.")
            with subprocess.Popen(
                [checked_node(), str(HERE / "visor_guardia.cjs")],
                stdin=subprocess.PIPE,
                stdout=subprocess.PIPE,
                stderr=subprocess.DEVNULL,
                creationflags=subprocess.CREATE_NO_WINDOW,
                cwd=ROOT,
            ) as proc:
                timer = threading.Timer(1200, proc.kill)
                timer.start()
                try:

                    def send(value):
                        proc.stdin.write((json.dumps(value) + "\n").encode())
                        proc.stdin.flush()

                    def collect():
                        value = json.loads(proc.stdout.readline(4096))
                        report["checks"].append(value)
                        print(value, flush=True)
                        return value

                    send({"active": ticket("activa"), "idle": ticket("ociosa")})
                    for _ in range(5):
                        check = collect()
                        require(check.get("both") is True, "Navegación interrumpida.")
                    require(check["seconds"] > portal.IDLE, "Falta tiempo de guardia.")
                    require(check["idle"] == [401, 401], "Expiración inconsistente.")
                    valid.clear()
                    send("revocar")
                    require(collect()["revoked"] == [403, 403], "Revocación inconsistente.")
                    valid.set()
                    send(ticket("activa"))
                    require(collect()["reauth"] == [True, True], "No se pudo reingresar.")
                    require(proc.wait(12) == 0, "Cierre del navegador.")
                    report["ok"] = True
                finally:
                    timer.cancel()
                    if proc.poll() is None:
                        proc.kill()
        finally:
            report.update(finished=stamp(), elapsed_s=round(time.monotonic() - begin, 2))
            with target.open("x", encoding="utf8") as fp:
                json.dump(report, fp, indent=2)


if __name__ == "__main__":
    arg = argparse.ArgumentParser(description=__doc__)
    arg.add_argument("--validar-copia", required=True)
    guard(arg.parse_args().validar_copia)
