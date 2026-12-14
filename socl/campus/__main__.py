"""Inicio local de prácticas. Una sola estación didáctica por instalación."""

import argparse
import json
import os
import secrets
import socket
import sys
import threading
import time
from concurrent.futures import ThreadPoolExecutor
from contextlib import ExitStack, closing

from integraciones.continuidad.custodia import private
from socl.__main__ import exclusive
from socl.avanzado import web
from socl.avanzado.__main__ import serve
from socl.avanzado.archivo import Ledger, check, secure, wall
from socl.avanzado.segmento import standby
from socl.centro.red import Red

from . import reserva
from .portal import Portal
from .practica import Basic, Integrated
from .programas import MODES, PROFILES, PROGRAMS, choose
from .sesion import (
    BASE,
    Federated,
    Local,
    cancel,
    folder,
    grant,
    info,
    log,
    read,
    save,
    snapshot,
    stopped,
)


def client_setup():
    from integraciones.yamcs.avanzado import Centro

    Federated().configure()
    Centro(campus=True).configurar()
    log("configurar", "ok")


def practice(args):
    resume = args.action == "reanudar"
    key = read(BASE / "ultimo.local")["key"] if resume else secrets.token_hex(8)
    path = folder(key)
    if resume:
        check(
            secure(path / "turno.sqlite").is_file() and secure(path / "turno.key").is_file(),
            "Falta libro. Usá Recuperar.",
        )
        with closing(Ledger(path)) as temp:
            spec = temp.state["course"]["spec"]
        check(
            spec["profile"] == "Essential",
            "Las prácticas con servicios requieren un ámbito nuevo. Conservá el corte previo.",
        )
    else:
        spec = choose(args.perfil, args.escenario, args.modalidad, args.demora, args.variante)
        check(not path.exists(), "No se reutiliza un espacio ocupado.")
    deferred = args.action == "preparar"
    check(not deferred or spec["profile"] != "Essential", "Essential se inicia directamente.")
    portal = Portal(spec["profile"])
    sid = secrets.token_hex(16)
    portal.instance = sid
    started = time.monotonic()
    mission = started
    stop = threading.Event()
    end = threading.Event()
    live = dict(
        sid=sid,
        profile=spec["profile"],
        pid=os.getpid(),
        terminal=False,
        services={},
        plan=dict(
            code=args.escenario,
            mode=spec["mode"],
            delay=spec["delay"],
            variant=spec["variant"],
            panel=bool(args.panel),
        )
        if deferred
        else None,
        state="inicio",
        phase="Verificando dependencias",
        key=key,
    )
    state_lock = threading.Lock()

    def update(**fields):
        with state_lock:
            live.update(fields)
            save(
                BASE / "pulso.local",
                dict(live, ts=wall(), seconds=round(time.monotonic() - started, 1)),
            )

    def pulse():
        next_heartbeat = time.monotonic() + 1
        while not end.wait(0.2):
            try:
                if not stop.is_set() and stopped(sid):
                    stop.set()
                if time.monotonic() >= next_heartbeat:
                    update()
                    next_heartbeat = time.monotonic() + 1
            except (ValueError, OSError):
                stop.set()
                break

    def service(name, value):
        with state_lock:
            live["services"][name] = value

    def phase(label):
        check(not stop.is_set(), "Inicio cancelado.")
        update(phase=label)
        print(label, flush=True)

    def started_ok():
        service("Hub", "Verificado")
        save(BASE / "ultimo.local", dict(key=key))
        log("iniciar", "ok", key)
        label = "Hub preparado"
        if live.get("panel"):
            label += " · " + live["panel"]
        update(
            phase=label,
            state="listo",
            startup=round(time.monotonic() - mission, 2),
            total=round(time.monotonic() - started, 2),
        )

    # Bajo el bloqueo exclusivo todavía no existe un pulso de esta sesión.
    secure(BASE / "cierre.local").unlink(missing_ok=True)
    worker = threading.Thread(target=pulse, daemon=True)
    update()
    worker.start()
    try:
        with ExitStack() as stack:
            phase("Verificando el puerto de práctica")
            with socket.socket() as probe:
                probe.bind((portal.host, portal.port))
            if portal.local:
                private(path)
                phase("Preparando libro, nave y enlace")
                access = Local(private(BASE / "escritorio"), sid)
                ctrl = stack.enter_context(closing(Basic(path)))
                ctrl.prepare(spec)
            else:
                from integraciones.tierra.recepcion import estacion
                from integraciones.yamcs.avanzado import Centro

                phase("Verificando acceso federado")
                access = Federated()
                y = Centro(campus=True)
                check(
                    (access.folder / "cliente.dpapi").is_file()
                    and (y.home / "cliente.dpapi").is_file(),
                    "Faltan los clientes del Campus. Usá Configurar con el proveedor disponible.",
                )
                access.provider()._post("token/introspect", token="sin-sesion")
                service("Keycloak", "Proveedor verificado")
                cyber = spec["profile"] == "Cyber Range"
                attended = spec["code"] == "CYB-03"
                # Un archivo vacío por reserva, sin permisos de turno ni lector asignado.
                reserved = secrets.token_hex(6)
                check(
                    not (y.home / "data" / reserved).exists()
                    and not (y.home / ("secreto-" + reserved + ".dpapi")).exists(),
                    "Ya existe ese archivo. Iniciá una práctica nueva.",
                )
                service("Yamcs", "Reservando archivo vacío")
                stack.callback(y.detener)
                preparation = stack.enter_context(ThreadPoolExecutor(max_workers=1))
                archive = preparation.submit(y.iniciar, reserved)
                service("Linux", "Preparando copia")
                phase("Preparando Yamcs y la copia de Linux con observabilidad")
                workers = stack.enter_context(standby())
                ground = stack.enter_context(
                    estacion(copia=args.copia, profesional=True, atendida=attended, cyber=cyber)
                )
                service("Linux", "Copia iniciada")
                service(
                    "Zabbix",
                    "Panel habilitado"
                    if ground.estado()["interfaces"].get("zabbix")
                    else "Sin panel",
                )
                if cyber and args.panel:
                    service("Wazuh Dashboard", "Iniciando")
                    dashboard = stack.enter_context(ThreadPoolExecutor(max_workers=1))
                    stack.callback(stop.set)

                    def start_dashboard():
                        try:
                            ready = ground.preparar_wazuh(cancel=stop)["ready"]
                        except (RuntimeError, OSError, ValueError, KeyError):
                            ready = False
                        service("Wazuh Dashboard", "Verificado" if ready else "Sin confirmar")
                        if not stop.is_set():
                            log("wazuh", "disponible" if ready else "indisponible", key)
                        return ready

                    panel = dashboard.submit(start_dashboard)
                phase("Comprobando el archivo reservado")
                archive.result()
                service("Yamcs", "Proceso iniciado")
                if deferred:
                    if cyber and args.panel:
                        phase("Verificando el panel y el agente de Wazuh")
                        check(panel.result() or stop.is_set(), "No se confirmó Wazuh Dashboard.")
                    service("Yamcs", "Comprobando enlaces")

                    def verify():
                        check(
                            all(w.child.is_alive() and w.step == 0 for w in workers),
                            "Falta un proceso de la reserva o ya recibió tramas.",
                        )
                        reserva.verify(ground, y, access, cyber and args.panel)
                        service("Yamcs", "Archivo vacío verificado")

                    mission = (
                        reserva.wait(sid, stop, update, verify, started)
                        if not stop.is_set()
                        else None
                    )
                    if mission is None:
                        update(
                            state="cierre",
                            reservation=None,
                            phase="Retirando la reserva sin iniciar la práctica",
                        )
                        stack.close()
                        log("preparar", "cancelado", sid)
                        update(state="cerrado", phase="Reserva retirada sin abrir libro")
                        return
                phase("Comprobando la primera trama y el archivo de práctica")
                private(path)
                net = Red(ground, y, access, interactive=False)
                ctrl = stack.enter_context(
                    closing(Integrated(path, net, reserved_run=reserved, workers=workers))
                )
                ctrl.prepare(spec)
                phase("Conciliando la primera trama con Yamcs")
                stack.callback(net.close)
                service("Yamcs", "Esperando acuse")
                net.start(ctrl)
                for _ in range(120):
                    if (
                        net.y.get("available")
                        and not net.failure
                        and net.cursor == ctrl.store.total
                    ):
                        break
                    if stop.wait(0.25):
                        break
                else:
                    raise RuntimeError("Yamcs no confirmó la carga inicial.")
                if not stop.is_set():
                    service("Yamcs", "Archivo conciliado")
                if cyber and args.panel and panel.done():
                    panel.result()
            phase("Activando Meridiano y Open MCT")
            app = web.create(ctrl, access, campus=portal)
            stack.callback(portal.close)

            def serving():
                try:
                    serve(
                        ctrl,
                        access,
                        app=app,
                        endpoint=(portal.host, portal.port),
                        ready=started_ok,
                        external_stop=stop,
                    )
                finally:
                    stop.set()

            serving()
            update(state="cierre", phase="Cerrando consumidores y procesos")
        log("detener", "ok", key)
        update(state="cerrado", phase="Sesión cerrada y libro conservado")
    except BaseException as exc:
        msg = "Error de servicio. Revisá el diagnóstico y el registro local."
        if isinstance(exc, ValueError):
            msg = str(exc)[:220]
        if isinstance(exc, OSError):
            msg = "Puerto ocupado o dependencia local inaccesible. Revisá Diagnosticar."
        if isinstance(exc, FileNotFoundError):
            msg = "Faltan archivos de instalación, copia o perfil. Revisá Diagnosticar."
        log("iniciar", "error", key)
        update(state="error", phase=msg)
        raise
    finally:
        stop.set()
        end.set()
        worker.join(3)


def main():
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    parser.add_argument(
        "action",
        choices=[
            "iniciar",
            "preparar",
            "reanudar",
            "configurar",
            "detener",
            "estado",
            "abrir",
            "respaldar",
            "recuperar",
        ],
    )
    parser.add_argument("--perfil", choices=PROFILES, default=PROFILES[0])
    parser.add_argument("--escenario", choices=["Sorteo", *PROGRAMS], default="NOM")
    parser.add_argument("--modalidad", choices=MODES, default=MODES[0])
    parser.add_argument("--copia", default="cierre-01")
    parser.add_argument("--demora", type=int, default=0)
    parser.add_argument("--variante", type=int, default=0)
    parser.add_argument("--panel", action="store_true")
    parser.add_argument(
        "--terminal", action="store_true", help="Opción heredada. La consola se abre desde el Hub."
    )
    parser.add_argument("--libro")
    args = parser.parse_args()
    private(BASE)
    private(BASE / "libros")
    if args.action == "estado":
        print(json.dumps(info(), ensure_ascii=False))
    elif args.action == "detener":
        cancel()
    elif args.action == "abrir":
        os.startfile(grant(info()))
    elif args.action in ("respaldar", "recuperar"):
        key = args.libro or read(BASE / "ultimo.local")["key"]
        print(snapshot(key, args.action == "recuperar"))
    else:
        with exclusive(BASE):
            if args.action == "configurar":
                client_setup()
            else:
                practice(args)


if __name__ == "__main__":
    try:
        main()
    except (ValueError, OSError, RuntimeError) as e:
        sys.exit("No se completó la acción. " + str(e)[:240])
