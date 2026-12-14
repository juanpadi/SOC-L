"""Operación local del centro. Únicamente SOCL acepta acciones de misión."""

import argparse
import csv
import json
import re
import shutil
import subprocess
import sys
import time

from integraciones import identidad
from integraciones.yamcs import servidor

from . import instalar, linux, procesos
from .puente import STATUS

GUESTS = ("zabbix", "wazuh")
TOOLS = ("yamcs", *GUESTS)
COMPONENTS = ("todo", "servicios", *TOOLS, "puente", "socl", "identidad")
ACTIONS = (
    "instalar",
    "configurar",
    "activar",
    "usuarios",
    "iniciar",
    "detener",
    "estado",
    "diagnostico",
    "recuperar",
    "credenciales",
    "medir",
    "ensayar",
)


def service(name, action, capture=False):
    if name not in GUESTS:
        raise ValueError("Componente desconocido.")
    return subprocess.run(
        [*linux.WSL, "/opt/socl/" + name + "/lab.sh", action],
        capture_output=capture,
        check=True,
        timeout=2700 if action == "instalar" else 300,
    )


def private_dirs(with_scenario=False):
    # Sólo las carpetas de la nueva etapa creadas por el usuario en este laboratorio.
    directories = [linux.BASE]
    if with_scenario:
        for folder in ("escenarios", "conectores", "observacion"):
            target = linux.ROOT / ".local" / folder / "etapa4"
            if target.resolve() != target:
                raise ValueError("No se admiten enlaces en el laboratorio.")
            target.mkdir(parents=True, exist_ok=True)
            directories.append(target)
    protect(directories)


def protect(directories):
    identity = subprocess.check_output(["whoami.exe", "/user", "/fo", "csv", "/nh"]).decode("oem")
    sid = next(csv.reader(identity.splitlines()))[1]
    if not re.fullmatch(r"S-1-[0-9-]+", sid):
        raise ValueError("No se reconoció el identificador del usuario.")
    for target in directories:
        subprocess.run(
            [
                "icacls.exe",
                target,
                "/inheritance:r",
                "/grant:r",
                f"*{sid}:(OI)(CI)F",
                "*S-1-5-18:(OI)(CI)F",
                "*S-1-5-32-544:(OI)(CI)F",
            ],
            stdout=subprocess.DEVNULL,
            check=True,
            timeout=35,
        )


def install(part):
    if part == "identidad":
        identidad.install()
        return
    all_services = part in ("todo", "servicios")
    if part == "socl":
        raise ValueError("Para preparar el simulador usá Instalar.cmd.")
    if part == "yamcs" or all_services:
        print("Preparando Yamcs local en la unidad del proyecto.", flush=True)
        servidor.instalar()
    if part in GUESTS or all_services or part == "puente":
        print("Preparando la distribución exclusiva SOCL-Lab.", flush=True)
        linux.install()
        procesos.start("soporte")
        instalar.deploy("laboratorio")
        for name in GUESTS:
            if all_services or part == name:
                print("Preparando", name, flush=True)
                instalar.deploy(name)
                service(name, "instalar")


def start(part):
    if part == "identidad" or (part == "todo" and identidad.JAR.exists()):
        procesos.start("identidad")
        print("Keycloak local en", identidad.URL)
    all_services = part in ("todo", "servicios")
    if all_services and not procesos.running("soporte"):
        from .medir import memory

        if memory()["available_gib"] < 8:
            raise RuntimeError("Menos de 8 GiB disponibles. Iniciá componentes individuales.")
    if part in GUESTS or all_services or part == "puente":
        if shutil.disk_usage(linux.BASE).free < 5 * 1024**3:
            raise OSError("Quedan menos de 5 GiB libres en la unidad del proyecto.")
        linux.check_guest()
        procesos.start("soporte")
        instalar.guest("systemctl", "start", "socl-monitor")
    if part == "yamcs" or all_services:
        print("Iniciando Yamcs en 127.0.0.2:18090.", flush=True)
        servidor.iniciar()
    for name in GUESTS:
        if part == name or all_services:
            print("Iniciando", name, flush=True)
            service(name, "iniciar")
    if part == "puente" or all_services:
        procesos.start("puente")
        print("Puente de observación activo para el escenario etapa4.", flush=True)
    if part in ("socl", "todo"):
        if not (linux.ROOT / ".local" / "escenarios" / "etapa4" / "mission.sqlite").is_file():
            # Alta interactiva usando la rutina oficial del simulador.
            from socl.__main__ import main as console

            console(["--escenario", "etapa4", "--cuenta", "operador", "operador"])
        procesos.start("socl")
        if all_services:
            from .aceptacion import wait_ready

            wait_ready()
        print("Consola de misión en http://127.0.0.1:8765/ · Centro.cmd detener para cerrar.")


def stop(part):
    all_services = part in ("todo", "servicios")
    if part in ("socl", "todo"):
        procesos.stop("socl")
    if all_services or part == "puente":
        procesos.stop("puente")
    errors = []
    if all_services or part in GUESTS:
        if linux.DISTRO in linux.distros(True):
            linux.check_guest()
            for name in reversed(GUESTS):
                if part == name or all_services:
                    try:
                        service(name, "detener")
                    except subprocess.SubprocessError:
                        errors.append(name)
            if all_services and not errors:
                instalar.guest("systemctl", "stop", "socl-monitor")
        if all_services and not errors:
            procesos.stop("soporte")
    if all_services or part == "yamcs":
        servidor.detener()
    if part in ("todo", "identidad"):
        procesos.stop("identidad")
    if errors:
        raise RuntimeError("Cierre incompleto en " + ", ".join(errors))
    print("Cierre completado para", "los consumidores" if all_services else part)


def credentials(part):
    if not sys.stdout.isatty():
        raise ValueError("Las claves sólo se muestran en una terminal interactiva.")
    if part == "yamcs":
        print("consulta", json.loads((servidor.BASE / "acceso.json").read_bytes())["consulta"])
    elif part == "socl":
        demo = linux.BASE / "acceso-ensayo.json"
        if not demo.is_file():
            raise ValueError("Usá la cuenta que creaste en SOCL.")
        print(
            "Sólo emergencia de etapa4. Las cuentas personales se administran en Keycloak. Una rotación invalida estos datos."
        )
        for name, password in json.loads(demo.read_bytes()).items():
            print(name, password)
    elif part in GUESTS:
        linux.check_guest()
        service(part, "credenciales")
    else:
        raise ValueError("Elegí una herramienta por vez.")


def report(part):
    all_services = part in ("todo", "servicios")
    result = {}
    if part in ("todo", "identidad"):
        result["identidad"] = {
            "gestionado": procesos.running("identidad"),
            "disponible": identidad.ready(),
        }
    if all_services or part == "yamcs":
        result["yamcs"] = servidor.estado()
    if all_services or part in GUESTS:
        running = linux.DISTRO in linux.distros(True)
        for name in GUESTS:
            if all_services or name == part:
                try:
                    result[name] = (
                        json.loads(service(name, "estado", True).stdout)
                        if running
                        else {"available": False}
                    )
                except (ValueError, subprocess.SubprocessError):
                    result[name] = {"available": False, "error": "Sin diagnóstico"}
    if all_services or part in ("puente", "socl"):
        status = json.loads(STATUS.read_bytes()) if STATUS.exists() else {}
        age = round(time.time() - status.get("producer_at", 0) / 1000)
        result["socl"] = {
            "gestionado": procesos.running("socl"),
            "escenario": "etapa4",
            "pulso_reciente": -5 <= age < 30,
            "tm": status.get("tm_total"),
        }
        result["puente"] = {
            "activo": procesos.running("puente"),
            "estado": status.get("error"),
            "muestra": status.get("sample_seq"),
            "acuse": status.get("delivered"),
        }
    print(json.dumps(result, ensure_ascii=False, indent=2))


def main():
    parser = argparse.ArgumentParser(prog="Centro.cmd", description=__doc__, allow_abbrev=False)
    parser.add_argument("accion", nargs="?", default="iniciar", choices=ACTIONS)
    parser.add_argument("componente", nargs="?", default="todo", choices=COMPONENTS)
    args = parser.parse_args()
    action, part = args.accion, args.componente
    linux.paths()
    if action in ("instalar", "iniciar", "recuperar", "ensayar"):
        if (
            action == "ensayar"
            and (linux.ROOT / ".local" / "escenarios" / "etapa4" / "mission.sqlite").exists()
        ):
            raise ValueError("El ejercicio sólo admite un escenario nuevo.")
        private_dirs(part in ("socl", "todo", "puente", "servicios"))
    if action in ("configurar", "activar", "usuarios") and part != "identidad":
        parser.error("Indicá identidad como componente.")
    if action in ("activar", "usuarios"):
        from integraciones.identidad.cuentas import interactive

        interactive(action == "activar")
    elif action == "configurar":
        from integraciones.identidad import admin
        from integraciones.wazuh.cliente_saml import instalar as wazuh_sso
        from integraciones.yamcs.servidor.identidad import instalar as yamcs_sso
        from integraciones.zabbix.cliente_saml import instalar as zabbix_sso

        if servidor.estado()["available"]:
            raise ValueError("Detené Yamcs antes de configurar identidad.")
        procesos.start("identidad")
        admin.setup()
        yamcs_sso()
        zabbix_sso()
        wazuh_sso()
        print("Clientes registrados. Iniciá Yamcs y reiniciá la consola SOCL.")
    elif action == "instalar":
        install(part)
    elif action in ("iniciar", "recuperar"):
        if action == "recuperar":
            stop(part)
        start(part)
    elif action == "detener":
        stop(part)
    elif action == "credenciales":
        credentials(part)
    elif action == "diagnostico" and part == "todo":
        from .aceptacion import verify

        verify()
    elif action == "medir":
        from .medir import measure

        measure()
    elif action == "ensayar":
        from scripts.ensayo_centro import main as exercise

        start("servicios")
        exercise()
    else:
        report(part)


if __name__ == "__main__":
    try:
        main()
    except (ValueError, OSError, RuntimeError, subprocess.SubprocessError) as exc:
        sys.exit(f"Centro de operaciones · {exc}")
