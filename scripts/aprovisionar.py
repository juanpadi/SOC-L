"""Preparación supervisada de un centro nuevo con los comandos de la instalación."""

import json
import os
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
LOCAL = ROOT / ".local"
CENTRO = "integraciones.laboratorio"
CONTINUIDAD = "integraciones.continuidad"
COPY = "cierre-01"
PLAN = """Operations y Cyber Range · Plan para una instalación nueva
1. Comprobar Essential, memoria, disco y WSL. Rechazar un centro anterior.
2. Descargar Java, Yamcs y Linux. Crear SOCL-Lab e iniciar Zabbix y Wazuh.
3. Registrar los clientes de identidad e iniciar el centro con el operador local.
4. Revisar datos reales y autorizar por separado el corte para la copia cierre-01.
5. Verificar la copia y el centro. Dejar activo sólo el proveedor para el alta manual.
6. Asistente.cmd guía la configuración de SSO, roles y segundo factor.
Usá una sesión privada sin grabación. El directorio Samba AD es opcional."""


class Blocked(Exception):
    """Motivo local que se puede mostrar sin exponer la salida de un proveedor."""


def terminal():
    return all(s.isatty() for s in (sys.stdin, sys.stdout, sys.stderr))


def check_new():
    from integraciones.laboratorio import linux

    for item in (
        "etapa4",
        "identidad",
        "escenarios/etapa4",
        "observacion/etapa4",
        "conectores/etapa4",
    ):
        path = LOCAL / item
        if path.resolve() != path or os.path.lexists(path):
            raise Blocked("Ya hay datos del centro o una ruta enlazada.")
    if linux.DISTRO.casefold() in {name.casefold() for name in linux.distros()}:
        raise Blocked("SOCL-Lab ya está registrada. Conservá la distribución.")


def preflight():
    from integraciones.laboratorio.medir import memory
    from scripts import requisitos

    if (
        Path(sys.executable) != requisitos.PYTHON
        or os.environ.get("SOCL_LOCAL") != str(LOCAL)
        or not requisitos.inspect()["esencial"]
    ):
        raise Blocked("Usá el lanzador con Essential instalado.")
    if memory()["available_gib"] < 8 or shutil.disk_usage(ROOT).free < 12 * 1024**3:
        raise Blocked("Revisá la memoria y el disco disponibles.")
    if os.path.lexists(LOCAL / "etapa5"):
        raise Blocked("Ya hay datos de continuidad.")
    check_new()
    # Reserva atómica antes de la primera descarga. Nunca reutilizar una instalación parcial.
    (LOCAL / "etapa5").mkdir()


def run(module, *args):
    label = "Centro.cmd" if module == CENTRO else "Continuidad.cmd"
    print("Ejecutando", label, *args, flush=True)
    interactive = module == CENTRO and args == ("iniciar",)
    state = args[0] == "estado"
    result = subprocess.run(
        [sys.executable, "-B", "-m", module, *args],
        cwd=ROOT,
        check=True,
        stdin=None if interactive else subprocess.DEVNULL,
        stdout=subprocess.PIPE if state else None if interactive else subprocess.DEVNULL,
        stderr=None if interactive else subprocess.DEVNULL,
    )
    if state:
        return json.loads(result.stdout)


def available(name):
    item = run(CENTRO, "estado", name)[name]
    if name == "identidad":
        return item["gestionado"] is True and item["disponible"] is True
    services = item["services"]
    return (
        item["available"] is True
        and isinstance(services, dict)
        and bool(services)
        and all(active is True for active in services.values())
        and (name == "zabbix" or item["connected"] is True)
    )


def apply():
    print("Comprobando instalación nueva y recursos.", flush=True)
    preflight()
    run(CONTINUIDAD, "java")
    check_new()
    run(CENTRO, "instalar")
    for name in ("zabbix", "wazuh"):
        run(CENTRO, "iniciar", name)
    for name in ("zabbix", "wazuh"):
        if not available(name):
            raise RuntimeError
    run(CENTRO, "instalar", "identidad")
    run(CENTRO, "configurar", "identidad")
    print("Creá la clave local de emergencia cuando la pida Centro.")
    run(CENTRO, "iniciar")
    print(
        "Revisá Centro.cmd estado en otra consola privada. Confirmá el acuse y la telemetría "
        "en Yamcs. Pausá todas las misiones y cerrá las demás sesiones.\n"
        "El corte interrumpe y reanuda el centro. Después se dejará sólo identidad."
    )
    if input("Escribí CORTE para autorizarlo o pulsá Entrar para salir. ") != "CORTE":
        return 2
    run(CENTRO, "diagnostico")
    run(CONTINUIDAD, "respaldar", COPY)
    run(CONTINUIDAD, "verificar", COPY)
    run(CENTRO, "diagnostico")
    run(CENTRO, "detener")
    run(CENTRO, "iniciar", "identidad")
    if not available("identidad"):
        raise RuntimeError
    print("Copia verificada. Continuá con Configurar SSO y el alta manual del paso 4.")
    return 0


def main(args):
    try:
        if args in ([], ["--plan"], ["consultar"]):
            print(PLAN)
            if args == ["consultar"] and terminal():
                if input("Escribí APLICAR para comenzar o pulsá Entrar para salir. ") == "APLICAR":
                    return 10
            return 0
        if args != ["aplicar"] or not terminal():
            return 2
        code = apply()
        if not code:
            return 0
    except Blocked as error:
        print(error)
        return 1
    except (
        EOFError,
        KeyboardInterrupt,
        OSError,
        RuntimeError,
        ValueError,
        LookupError,
        TypeError,
        subprocess.SubprocessError,
    ):
        code = 1
    print(
        "Proceso interrumpido. Puede haber servicios activos. Conservá el estado y revisá "
        "docs/publicacion/aprovisionamiento.md antes de continuar."
    )
    return code


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
