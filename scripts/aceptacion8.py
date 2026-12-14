"""Tres puestos de práctica desechables consecutivos, con emisor de ensayo y cuentas efímeras."""

import argparse
import base64
import json
import secrets
import socket
import subprocess
import threading
import time
from contextlib import closing, contextmanager
from unittest.mock import patch

from integraciones.continuidad import ensayo, paquete
from integraciones.continuidad.custodia import private
from integraciones.ingenieria.perfil import decode_tm
from integraciones.tierra.ejercicio import exercise_e
from integraciones.tierra.recepcion import estacion
from integraciones.yamcs.avanzado import Centro
from scripts import aceptacion6 as base
from scripts import aceptacion7 as previous
from scripts.requisitos import checked_node
from socl.avanzado import web
from socl.avanzado.__main__ import serve
from socl.avanzado.acceso import Access
from socl.avanzado.archivo import ROOT, Ledger, check, secure
from socl.campus.portal import Portal
from socl.campus.practica import Integrated
from socl.campus.programas import choose
from socl.centro.red import Red
from socl.centro.turno import telegram

CASES = ("CYB-01", "CYB-02", "CYB-03")
EXTRA = {("127.0.0.12", n) for n in (18086, 19086, 18087)}


def wait(fn, limit=60):
    end = time.monotonic() + limit
    while time.monotonic() < end:
        value = fn()
        if value:
            return value
        time.sleep(0.5)
    raise RuntimeError("Sin confirmación de " + fn.__name__)


@contextmanager
def online(ctrl, access):
    app = web.create(ctrl, access, validation=True, campus=Portal("Cyber Range", validation=True))
    stop = threading.Event()
    ready = threading.Event()
    t = threading.Thread(
        target=serve,
        args=(ctrl, access, True),
        kwargs=dict(
            endpoint=(previous.HOST, previous.PORT), app=app, external_stop=stop, ready=ready.set
        ),
        daemon=True,
    )
    t.start()
    try:
        check(ready.wait(10), "El Hub no arrancó.")
        previous.web_ready()
        yield
        check(t.is_alive(), "Cierre prematuro.")
    finally:
        stop.set()
        t.join(40)
        check(not t.is_alive(), "Sigue activo el servidor.")


def archive(ctrl):
    net = ctrl.network

    def reconciled():
        return (
            not net.failure
            and net.cursor == ctrl.store.total == net.y.get("packets")
            and net.y.get("available")
        )

    wait(reconciled)

    def archived():
        return net.server.api("/api/archive/austral/packets?order=asc&limit=500").get("packets", [])

    wait(lambda: len(archived()) == ctrl.store.total)
    rows = ctrl.store.receptions(limit=500)
    packets = sorted(archived(), key=lambda v: v["sequenceNumber"])
    for i, (row, packet) in enumerate(zip(rows, packets, strict=True), 1):
        check(
            packet["sequenceNumber"] == i
            and decode_tm(base64.b64decode(packet["packet"], validate=True)) == telegram(row),
            "Diferencia entre recepción y Yamcs.",
        )
    return len(packets)


def case(ctrl, code, names, access):
    g = ctrl.network.ground

    def act(action, role="controller", **kw):
        ctrl.execute("prueba-" + role, [role], ctrl.store.revision, dict(action=action, **kw))
        return ctrl.view([role])

    def step(n):
        return act("step", seconds=n)

    result = {}
    check(archive(ctrl) == 1, "Apertura incongruente.")
    print(code, "en línea", flush=True)
    if code == "CYB-01":
        with online(ctrl, access):
            proc = subprocess.run(
                [checked_node(), "scripts/cyber8.cjs", names[0], names[2], names[4]],
                cwd=ROOT,
                timeout=220,
                stdout=subprocess.PIPE,
                text=True,
                check=True,
                encoding="utf8",
            )
            result.update(json.loads(proc.stdout))
    else:
        admin, engineer = g._evidence["login"]
        if code == "CYB-02":

            def failure():
                g._wait_service(True)
                before = step(5)["last"]["seq"]
                step(5)
                down = g._wait_service(False)
                broken = step(20)
                check(
                    broken["last"]["seq"] == before
                    and broken["centro"]["age"] == 25
                    and broken["now"]["station"] == "COR",
                    "El corte no retuvo la última TM.",
                )
                check(archive(ctrl) == 2, "Yamcs recibió paquetes durante el corte.")
                native = g._recover_test()
                up = g._wait_service(True, down["measured"])
                fresh = step(10)
                check(
                    fresh["last"]["seq"] > before and fresh["centro"]["age"] == 0,
                    "Falta una recepción posterior.",
                )
                result.update(
                    antes=before,
                    perdidas=broken["centro"]["delivery"]["lost"],
                    despues=fresh["last"]["seq"],
                    zabbix=[down["value"], up["value"]],
                    linux=native,
                )

            exercise_e(
                g, g._auth, g._op, admin, engineer, None, engineering=failure, engineering_only=True
            )
        else:
            step(10)
            identity = exercise_e(g, g._auth, g._op, admin, engineer, None)
            check(identity["ok"], "No se confirmó el cierre de identidad.")
            g._refresh_id()
            wait(lambda: g._alerts("110747"))
            result.update(identity["observed"])
            after = step(5)
            check(not after["commands"], "La identidad de aula no debe recibir acceso a mando.")
            result["ordenes"] = len(after["commands"])
        archive(ctrl)
        act("range", "analyst", operation="verify")
    course = ctrl.store.state["course"]
    check(course["flags"]["verified"] == ctrl.store.state["last"]["seq"], "Verificación ausente.")
    result.update(
        paquetes=archive(ctrl),
        hitos=course["markers"],
        libro=ctrl.store.run,
        tierra=g.estado()["run_id"],
    )
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--caso", nargs="+", choices=CASES, default=CASES)
    parser.add_argument("--copia", default="cierre-01")
    args = parser.parse_args()
    for addr in [
        *EXTRA,
        (previous.HOST, previous.PORT),
        ("127.0.0.9", 18090),
        ("127.0.0.5", 18082),
        ("127.0.0.13", 18083),
    ]:
        with socket.socket() as sock:
            sock.bind(addr)
    dest = private(ROOT / ".local/etapa8/aceptacion" / secrets.token_hex(8))
    print("Evidencia", dest.name, flush=True)
    with paquete.temp() as work:
        restore = work / "copia"
        meta = paquete.open_backup(paquete.named("copias", args.copia), restore)["metadata"]
        check(meta["kind"] == "fria" and meta["keycloak"] == ensayo.KC, "Copia no compatible.")
        with (
            patch.object(base, "DESTINATIONS", base.DESTINATIONS | EXTRA),
            previous.isolated(restore),
        ):
            access = Access(work / "turno")
            access.configure()
            y = Centro(validation=True)
            y.configurar()
            with base._accounts(access) as names:
                for code in args.caso:
                    started = time.monotonic()
                    path = access.folder / code
                    print("Iniciando", code, flush=True)
                    with estacion(
                        copia=args.copia, validacion=True, profesional=True, cyber=True
                    ) as g:
                        net = Red(g, y, access, validation=True, interactive=True)
                        with closing(Integrated(path, net, validation=True)) as ctrl:
                            ctrl.prepare(choose("Cyber Range", code, "Individual", 0, 0))
                            try:
                                net.start(ctrl)
                                result = case(ctrl, code, names, access)
                                result.update(
                                    revision=ctrl.store.revision, cadena=ctrl.store.head.hex()
                                )
                            finally:
                                net.close()
                    with closing(Ledger(path)) as book:
                        check(
                            book.head.hex() == result["cadena"]
                            and book.total == result["paquetes"],
                            "Fallo de reapertura.",
                        )
                    result.update(duracion=round(time.monotonic() - started, 2))
                    with secure(dest / (code + ".json")).open("x", encoding="utf8") as f:
                        json.dump(result, f, ensure_ascii=False, allow_nan=False, indent=2)
                    print(
                        code,
                        "verificado",
                        result["paquetes"],
                        "paquetes",
                        result["duracion"],
                        "s",
                        flush=True,
                    )
            check(
                not any(base.admin.find(n) or base.admin._test_path(n).exists() for n in names),
                "Cuentas residuales.",
            )


if __name__ == "__main__":
    main()
