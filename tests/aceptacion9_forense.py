"""Piloto optativo. Copias desechables y usuarios de prueba, sin tocar las instancias de operación."""

import argparse
import json
import os
import secrets
import shutil
import socket
import subprocess
import threading
import time
from contextlib import ExitStack, closing, contextmanager
from unittest.mock import patch

from integraciones.continuidad import ensayo, paquete
from integraciones.continuidad.custodia import private
from integraciones.identidad import admin, cuentas
from integraciones.tierra import portal
from integraciones.tierra.recepcion import estacion
from integraciones.yamcs.avanzado import Centro
from scripts import aceptacion6 as base
from scripts import aceptacion7 as turn
from scripts import aceptacion8 as hub
from scripts.requisitos import checked_node
from socl.avanzado.acceso import Access
from socl.avanzado.archivo import ROOT, Ledger, check, secure
from socl.campus.practica import Integrated
from socl.campus.programas import choose
from socl.centro.red import Red
from socl.ubicacion import en_unidad_local

# Exclusivos de este proceso. No reservar los puentes de una sesión de Campus.
PANELS = {"zabbix": ("127.0.0.43", 18083), "wazuh": ("127.0.0.44", 18444)}


@contextmanager
def participants(access, include_security):
    with base._accounts(access) as names, ExitStack() as cleanup:
        users = [names[0], names[4]]
        for role in ("ground", "security") if include_security else ("ground",):
            name = "ensayo-9" + role[:2] + "-" + secrets.token_hex(5)
            uid = admin.test_user(name, [])
            cleanup.callback(base._remove, name)
            cuentas.link_shift(uid, cuentas.shift_group())
            access.assign(uid, [role], scope="turno")
            check(access.resolve(uid, "turno")[1] == [role], "Permiso inesperado.")
            users.append(name)
        yield users, names[2]


def chromium(work, dest, scenario, users, dashboard, lesson):
    profile = private(work / ("perfil-" + scenario))
    env = {k: os.environ[k] for k in ("SystemRoot", "WINDIR", "PATH", "COMSPEC") if k in os.environ}
    for key in ("TEMP", "TMP", "TMPDIR", "USERPROFILE", "HOME", "APPDATA", "LOCALAPPDATA"):
        env[key] = str(profile)
    env.update(
        PLAYWRIGHT_BROWSERS_PATH=str(ROOT / ".local/browsers"), NODE_DISABLE_COMPILE_CACHE="1"
    )
    if lesson:
        env["SOCL_GUIA_FORENSE"] = "1"
    proc = subprocess.run(
        [
            checked_node(),
            "tests/aceptacion9_forense.cjs",
            dest.name,
            scenario,
            "panel" if dashboard else "gestor",
            *users,
        ],
        cwd=ROOT,
        env=env,
        timeout=540,
    )
    check(proc.returncode == 0, "Falló la interfaz de " + scenario)
    return json.loads((dest / scenario / "navegador.json").read_text("utf8"))


def case(work, dest, scenario, users, access, server, dashboard, lesson=False):
    started = time.monotonic()
    path = access.folder / scenario
    private(dest / scenario)
    print(scenario, "iniciando", flush=True)
    with estacion(
        copia="cierre-01", atendida=scenario == "CYB-03", profesional=True, cyber=True
    ) as ground:
        print("Estación disponible", flush=True)
        net = Red(ground, server, access, validation=True, interactive=True)
        with closing(Integrated(path, net, validation=True)) as ctrl:
            ctrl.prepare(choose("Cyber Range", scenario, "Individual", 0, 0))
            stop = threading.Event()
            worker = None
            try:
                net.start(ctrl)
                check(
                    hub.archive(ctrl) == 1 and ground.pantalla()["integra"],
                    "Inicio sin integridad.",
                )
                if dashboard:

                    def dashboards():
                        status = ground.preparar_wazuh(cancel=stop)
                        print("Tablero disponible", bool(status.get("ready")), flush=True)

                    worker = threading.Thread(target=dashboards, daemon=True)
                    worker.start()
                with hub.online(ctrl, access):
                    result = chromium(work, dest, scenario, users, dashboard, lesson)
                count = hub.archive(ctrl)
                state = ctrl.store.state
                course = state["course"]
                check(
                    course["flags"]["verified"] == state["last"]["seq"],
                    "Falta verificación técnica.",
                )
                if dashboard or scenario != "CYB-01":
                    check(
                        state["closed"]
                        and result["closed"]
                        and course["review"]["marks"] == result["syntheticReview"]["marks"]
                        and len(course["review"]["marks"])
                        == len(result["syntheticReview"]["checks"])
                        and "sintético" in course["review"]["feedback"],
                        "Falta el cierre sintético del ejercicio.",
                    )
                ctrl.store.verify()
                result.update(
                    yamcs=count,
                    run=ctrl.store.run,
                    ground=ground.estado()["run_id"],
                    revision=ctrl.store.revision,
                    chain=ctrl.store.head.hex(),
                    markers=course["markers"],
                )
            finally:
                stop.set()
                if worker:
                    worker.join(15)
                net.close()
    with closing(Ledger(path)) as book:
        check(book.head.hex() == result["chain"] and book.total == count, "Fallo de reapertura.")
        if dashboard or scenario != "CYB-01":
            book.verify()
            reopened = book.state["course"]
            check(
                book.state["closed"]
                and book.state["handover"] == state["handover"]
                and reopened["review"] == course["review"]
                and reopened["records"] == course["records"]
                and reopened["flags"]["verified"] == book.state["last"]["seq"]
                and reopened["review"]["by"] != reopened["flags"]["receipt"]["by"],
                "Cierre, evaluación o acuse pendiente al reabrir el libro.",
            )
            result.update(
                reopened=True, notes=len(reopened["records"]), checked=reopened["flags"]["verified"]
            )
    result.update(seconds=round(time.monotonic() - started, 2))
    with secure(dest / scenario / "resultado.json").open("x", encoding="utf8") as f:
        json.dump(result, f, ensure_ascii=False, allow_nan=False, indent=2)
    print(scenario, "verificado", count, "paquetes", result["seconds"], "s", flush=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--caso",
        nargs="+",
        choices=("CYB-01", "CYB-02", "CYB-03", "CYB-05", "CYB-06", "CYB-07", "CYB-08"),
        default=["CYB-01"],
    )
    parser.add_argument(
        "--leccion",
        action="store_true",
        help="Grabar sólo consola y expediente de CYB-01, con locución y subtítulos. Incluye --panel.",
    )
    parser.add_argument(
        "--panel",
        action="store_true",
        help="Exigir Wazuh, Open MCT, archivo de Yamcs y cierre con revisión sintética para CYB-01.",
    )
    args = parser.parse_args()
    if args.leccion:
        check(
            args.caso == ["CYB-01"] and shutil.which("ffmpeg") and shutil.which("ffprobe"),
            "La lección sólo admite CYB-01 y requiere FFmpeg local.",
        )
        args.panel = True
    check(len(set(args.caso)) == len(args.caso), "Repetí con otro lote.")
    check(en_unidad_local(ROOT) and ROOT.resolve() == ROOT, "Ruta no autorizada.")
    extras = hub.EXTRA if "CYB-03" in args.caso else set()
    for target in [
        *extras,
        (turn.HOST, turn.PORT),
        ("127.0.0.9", 18090),
        ("127.0.0.5", 18082),
        *PANELS.values(),
    ]:
        with socket.socket() as sock:
            sock.bind(target)
    dest = private(ROOT / ".local/etapa9/forense" / secrets.token_hex(8))
    print("Ensayo de navegador", dest.name, flush=True)
    with paquete.temp() as work:
        restore = work / "copia"
        meta = paquete.open_backup(paquete.named("copias", "cierre-01"), restore)["metadata"]
        check(meta["kind"] == "fria" and meta["keycloak"] == ensayo.KC, "Copia no compatible.")
        with (
            patch.object(portal, "ADDRESSES", PANELS),
            patch.object(base, "DESTINATIONS", base.DESTINATIONS | extras),
            turn.isolated(restore),
        ):
            check(admin.HOST == "127.0.0.5", "Emisor no autorizado.")
            access = Access(work / "turno")
            access.configure()
            y = Centro(validation=True)
            y.configurar()
            with participants(access, "CYB-03" in args.caso) as (names, teacher):
                failed = []
                for scenario in args.caso:
                    dashboard = args.panel and scenario == "CYB-01"
                    users = names[:] if scenario == "CYB-03" else names[:3]
                    if dashboard or scenario != "CYB-01":
                        users.append(teacher)
                    try:
                        case(work, dest, scenario, users, access, y, dashboard, args.leccion)
                    except ValueError as error:
                        if str(error) != "Falló la interfaz de " + scenario:
                            raise
                        failed.append(scenario)
                        print(scenario, "no verificado", flush=True)
            check(
                not any(admin.find(n) or admin._test_path(n).exists() for n in (*names, teacher)),
                "Cuentas residuales.",
            )
            check(not failed, "Faltan casos " + ", ".join(failed))
    if args.leccion:
        from scripts.narrar9 import encode

        encode(dest / "CYB-01", 0, "04-Investigacion-y-recuperacion")


if __name__ == "__main__":
    main()
