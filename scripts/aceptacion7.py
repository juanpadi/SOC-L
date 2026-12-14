"""Aceptación integral aislada, con un solo turno y consumidores de larga duración."""

import argparse
import base64
import http.client
import json
import os
import queue
import secrets
import socket
import subprocess
import sys
import threading
import time
from contextlib import ExitStack, closing, contextmanager
from pathlib import Path
from unittest.mock import patch

from integraciones.continuidad import ensayo, paquete
from integraciones.continuidad.custodia import private
from integraciones.ingenieria.perfil import decode_tm
from integraciones.tierra.recepcion import estacion
from integraciones.yamcs.avanzado import Centro
from integraciones.yamcs.servidor import _ms
from scripts import aceptacion6 as base
from scripts.requisitos import checked_node
from socl.avanzado import __main__ as servicio
from socl.avanzado import acceso, web
from socl.avanzado.archivo import Ledger, check, secure
from socl.centro.__main__ import HOME, connected
from socl.centro.turno import telegram

HOST = "127.0.0.10"
PORT = 8766
ORIGIN = f"http://{HOST}:{PORT}"
ROOT = Path(__file__).resolve().parents[1]


@contextmanager
def isolated(root):
    extra = {(HOST, PORT), ("127.0.0.9", 18090), ("127.0.0.6", 18086), ("127.0.0.6", 19086)}
    with ExitStack() as stack:
        stack.enter_context(patch.object(base, "DESTINATIONS", base.DESTINATIONS | extra))
        stack.enter_context(base._sandbox(root))
        stack.enter_context(patch.object(servicio, "HOST", HOST))
        for module in (acceso, web):
            stack.enter_context(patch.multiple(module, HOST=HOST, ORIGIN=ORIGIN))
        stack.enter_context(patch.object(acceso, "CALLBACK", ORIGIN + "/auth/callback"))
        yield


def web_ready():
    with closing(http.client.HTTPConnection(HOST, PORT, timeout=2)) as conn:
        conn.request("GET", "/api/state")
        res = conn.getresponse()
        check(res.status == 401, "Recurso sin sesión.")
        res.read()


@contextmanager
def serve(ctrl, access):
    thread = threading.Thread(target=servicio.serve, args=(ctrl, access, True), daemon=True)
    thread.start()
    try:
        for _ in range(40):
            try:
                web_ready()
                break
            except OSError:
                time.sleep(0.2)
        else:
            raise RuntimeError("Puesto sin respuesta.")
        yield
        check(thread.is_alive(), "Cierre prematuro de Meridiano.")
    finally:
        secure(access.folder / "detener").touch()
        thread.join(35)
        check(not thread.is_alive(), "No se pudo cerrar el puesto.")


class Browser:
    def __init__(self, names, profile, dest):
        env = {
            k: os.environ[k] for k in ("SystemRoot", "WINDIR", "PATH", "COMSPEC") if k in os.environ
        }
        env.update(
            {
                k: str(profile)
                for k in ("TEMP", "TMP", "TMPDIR", "USERPROFILE", "HOME", "APPDATA", "LOCALAPPDATA")
            }
        )
        env.update(
            PLAYWRIGHT_BROWSERS_PATH=str(ROOT / ".local/browsers"), NODE_DISABLE_COMPILE_CACHE="1"
        )
        self.proc = subprocess.Popen(
            [checked_node(), str(ROOT / "scripts/turno7.cjs"), dest.name, *names],
            cwd=ROOT,
            env=env,
            creationflags=subprocess.CREATE_NO_WINDOW,
            stdin=subprocess.PIPE,
            stdout=subprocess.PIPE,
            text=True,
            encoding="utf-8",
            bufsize=1,
        )
        self.msg = queue.Queue()

        def read():
            for line in self.proc.stdout:
                self.msg.put(line)
            self.msg.put(None)

        self.thread = threading.Thread(target=read, daemon=True)
        self.thread.start()

    def wait(self, name, send=True):
        if send:
            self.proc.stdin.write(name + "\n")
            self.proc.stdin.flush()
        try:
            raw = self.msg.get(timeout=175)
        except queue.Empty as exc:
            raise RuntimeError("Fase sin respuesta " + name) from exc
        check(raw, "El navegador no completó la fase " + name)
        received = json.loads(raw)
        check(received["phase"] == name, "Fase inesperada.")
        print(name, json.dumps(received["observation"], ensure_ascii=False)[:600], flush=True)
        return received["observation"]

    def close(self):
        if self.proc.stdin:
            self.proc.stdin.close()
        try:
            self.proc.wait(8)
        except subprocess.TimeoutExpired:
            self.proc.terminate()
            self.proc.wait(8)
        self.thread.join(4)
        self.proc.stdout.close()


def verify_archive(ctrl, y):
    """El orden de generación del archivo puede diferir del de entrega."""
    with ctrl.lock:
        rows = ctrl.store.receptions(limit=500)
        check(len(rows) == ctrl.store.total, "Faltan recepciones en el libro.")
        native = {c["native"] for c in ctrl.store.state["commands"] if c.get("native")}
    packets = y.api("/api/archive/austral/packets?order=asc&limit=500")["packets"]
    ordered = sorted(packets, key=lambda item: item["sequenceNumber"])
    check(len(ordered) == len(rows), "Cantidad archivada diferente.")
    for index, (packet, row) in enumerate(zip(ordered, rows, strict=True), 1):
        check(
            packet["sequenceNumber"] == index
            and _ms(packet["generationTime"]) == row["utc"]
            and _ms(packet["receptionTime"]) == row["received"]
            and decode_tm(base64.b64decode(packet["packet"], validate=True)) == telegram(row),
            f"El paquete {index} no coincide con el registro del turno.",
        )
    commands = y.api("/api/archive/austral/commands?limit=100")["commands"]
    # SYS_QUERY, TCS_ISOLATE y SYS_MODE pasan por el historial nativo.
    check(len(commands) == len(native) == 3, "Cantidad de solicitudes inconsistente.")
    for command in commands:
        attrs = {item["name"]: item["value"].get("stringValue") for item in command["attr"]}
        check(
            attrs.get("SolicitudSOCL") in native
            and attrs.get("Verifier_Verificado_Status") == "OK"
            and attrs.get("CommandComplete_Status") == "OK",
            "Falta correlación o verificación del TC.",
        )
        native.remove(attrs["SolicitudSOCL"])
    return dict(packets=len(ordered), commands=len(commands))


def acceptance(ctrl, access, names, work, dest, tierra, y):
    results = {}
    net = ctrl.network
    profile = private(work / "browser")
    with serve(ctrl, access), closing(Browser(names, profile, dest)) as browser:
        results["apertura"] = browser.wait("apertura", False)
        for phase in ["A", "E", "B"]:
            results[phase] = browser.wait(phase)

        def during(phase):
            results[phase] = browser.wait(phase)

        live = tierra.aceptar(during)
        check(all(live[k]["ok"] for k in ("C", "D", "FIM")), "Verificación de tierra incompleta.")
        results.update(live)
        results["F"] = browser.wait("F")
        with ctrl.lock:
            before = ctrl.store.total
            run = ctrl.store.run
        check(before == y.estado()["packets"], "Faltan paquetes previos al reinicio.")
        results["pre_restart"] = verify_archive(ctrl, y)
        old = y.process.pid
        net.restart()
        check(y.process.pid != old, "No cambió el proceso de Yamcs.")
        check(y.estado()["packets"] == before, "Cambio de cursor al reiniciar.")
        results["G"] = browser.wait("G")
        results["G"].update(
            pid_anterior=old,
            pid_nuevo=y.process.pid,
            previas=before,
            verificado=verify_archive(ctrl, y),
        )
        # El rol de análisis sólo existe en la copia. Una baja de sesión del
        # proveedor de la misión debe revocar también el acceso al puesto.
        uid = base.admin.find(names[-1])["id"]
        base.admin.request("POST", "/users/" + uid + "/logout")
        check(
            not base.admin.request("GET", "/users/" + uid + "/sessions"),
            "Sigue la sesión de análisis.",
        )
        results["H"] = browser.wait("H")
        check(browser.proc.wait(15) == 0, "El cierre del navegador falló.")
        with ctrl.lock:
            ctrl.store.verify()
            results["cierre"] = dict(
                run=run,
                revision=ctrl.store.revision,
                recepciones=ctrl.store.total,
                sha_mac=ctrl.store.head.hex(),
                yamcs=y.estado()["packets"],
                sesion_tierra=tierra.estado()["run_id"],
            )
            check(
                results["cierre"]["recepciones"] == results["cierre"]["yamcs"],
                "Falta conciliación.",
            )
    return results


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--copia", default="cierre-01")
    args = p.parse_args()
    for address in ((HOST, PORT), ("127.0.0.9", 18090), ("127.0.0.5", 18082), ("127.0.0.6", 18086)):
        with socket.socket() as test:
            test.bind(address)
    dest = private(HOME / "aceptacion" / secrets.token_hex(8))
    print("Sesión de validación", dest.name, flush=True)
    start = time.monotonic()
    with paquete.temp() as work:
        restore = work / "copia"
        meta = paquete.open_backup(paquete.named("copias", args.copia), restore)["metadata"]
        check(
            meta["kind"] == "fria" and meta["keycloak"] == ensayo.KC,
            "Se requiere una copia integral compatible.",
        )
        with isolated(restore):
            access = acceso.Access(work / "turno")
            access.configure()
            y = Centro(validation=True)
            y.configurar()
            print("Proveedor restaurado. Iniciando recepción privada.", flush=True)
            with (
                estacion(copia=args.copia, validacion=True) as tierra,
                base._accounts(access) as names,
            ):
                with connected(access, tierra, y, validation=True, interactive=True) as ctrl:
                    print("Turno con transporte y dos enlaces de Yamcs.", flush=True)
                    results = acceptance(ctrl, access, names, work, dest, tierra, y)
                with closing(Ledger(access.folder / "operacion")) as book:
                    check(
                        book.total == results["cierre"]["recepciones"]
                        and book.head.hex() == results["cierre"]["sha_mac"],
                        "No se pudo reabrir el registro.",
                    )
                    check(
                        book.state["handover"] and book.state["closed"], "Faltan relevo o cierre."
                    )
            check(
                not any(base.admin.find(n) or base.admin._test_path(n).exists() for n in names),
                "Cuentas residuales.",
            )
    results["elapsed"] = round(time.monotonic() - start, 2)
    with secure(dest / "resultado.json").open("x", encoding="utf-8") as out:
        json.dump(results, out, ensure_ascii=False, indent=2, allow_nan=False)
    print(
        "A–H confirmados. Archivo reabierto. Copias y cuentas de validación retiradas.", flush=True
    )


if __name__ == "__main__":
    try:
        main()
    except (ValueError, RuntimeError, OSError, subprocess.SubprocessError) as exc:
        sys.exit(f"Se interrumpió la aceptación. {exc}")
