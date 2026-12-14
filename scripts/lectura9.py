"""Inspección visual de una práctica Essential con un navegador desechable."""

import argparse
import os
import secrets
import subprocess
import threading

from scripts.requisitos import checked_node


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--medir", action="store_true", help="Guardar diagnóstico sin exigir mejoras"
    )
    parser.add_argument(
        "--portada", action="store_true", help="Inicio y Academia sin servicios ni práctica"
    )
    args = parser.parse_args()
    os.environ["SOCL_VALIDACION_ESSENTIAL"] = secrets.token_hex(8)
    from socl.campus.inicio import ROOT, Server

    out = ROOT / ".local/etapa9" / ("lecturabase" if args.medir else "lectura")
    if args.portada:
        out = out.with_name(out.name + "Inicio")
    if out.resolve() != out:
        raise ValueError
    out.mkdir(parents=True, exist_ok=True)
    os.environ["PLAYWRIGHT_BROWSERS_PATH"] = str(ROOT / ".local/browsers")
    os.environ["TEMP"] = os.environ["TMP"] = str(ROOT / ".local/tmp")
    with Server() as server:
        thread = threading.Thread(target=server.listen, daemon=True)
        thread.start()
        try:
            subprocess.run(
                [
                    checked_node(),
                    "scripts/lectura9.cjs",
                    str(out),
                    "medir" if args.medir else "validar",
                    "inicio" if args.portada else "operacion",
                ],
                text=True,
                input=server.url(),
                cwd=ROOT,
                check=True,
                timeout=210,
            )
            if args.portada and server.desk.job is not None:
                raise RuntimeError("La inspección de portada inició un ejercicio.")
        finally:
            server.desk.done = True
            thread.join(3)
            job = server.desk.job
            if job and job.poll() is None:
                from socl.campus.sesion import cancel, info

                if info():
                    cancel()
                job.wait(timeout=60)


if __name__ == "__main__":
    main()
