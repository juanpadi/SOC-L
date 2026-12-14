"""Control explícito de la instancia local de consulta."""

import argparse
import json
import subprocess
import sys

from . import BASE, _safe, api, detener, estado, iniciar, instalar, pid


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "accion", choices=("instalar", "iniciar", "estado", "detener", "probar", "credenciales")
    )
    action = parser.parse_args().accion
    try:
        if action == "credenciales":
            if not sys.stdout.isatty():
                parser.error("Las credenciales se muestran sólo en una consola interactiva.")
            data = json.loads(_safe(BASE / "acceso.json").read_bytes())
            print("Usuario    consulta")
            print("Contraseña", data["consulta"])
            return 0
        if action == "instalar":
            instalar()
            print(json.dumps({"installed": True, "version": "5.14.2"}))
            return 0
        if action == "iniciar":
            iniciar()
        elif action == "detener":
            detener()
            print(json.dumps({"stopped": True}))
            return 0
        status = dict(estado(), pid=pid())
        if action == "probar":
            status["commands"] = api("/api/mdb/socl/commands?limit=1")["totalSize"]
            status["alarms"] = len(api("/api/archive/socl/alarms").get("alarms", []))
            status["user"] = api("/api/user")["name"]
        print(json.dumps(status, ensure_ascii=False))
        return int(
            action != "estado"
            and (
                not status["connected"]
                or status["error"] is not None
                or status.get("commands", 0) != 0
            )
        )
    except (OSError, RuntimeError, ValueError, KeyError, subprocess.SubprocessError) as exc:
        print(
            f"No se pudo completar {action} ({type(exc).__name__}). Revisá {BASE} y yamcs.log.",
            file=sys.stderr,
        )
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
