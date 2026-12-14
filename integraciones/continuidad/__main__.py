"""Continuidad de SOCL. Ninguna restauración escribe en el centro en servicio."""

import argparse
import json
import sqlite3
import subprocess
import sys
from getpass import getpass
from zipfile import BadZipFile

from . import custodia, paquete


def password(confirm=False):
    if not sys.stdin.isatty() or not sys.stdout.isatty():
        raise ValueError("Se requiere una terminal privada.")
    result = getpass("Frase de recuperación independiente (20 o más caracteres): ")
    if confirm and result != getpass("Confirmá la frase: "):
        raise ValueError("No coincide la confirmación.")
    return result


def main(argv=None):
    parser = argparse.ArgumentParser(
        prog="scripts\\Continuidad.cmd", description=__doc__, allow_abbrev=False
    )
    sub = parser.add_subparsers(dest="action", required=True)
    sub.add_parser("ver", help="Consultar la cuenta de rescate sólo en una terminal privada.")
    sub.add_parser("guardar", help="Guardar o actualizar la copia de la cuenta, sin rotarla.")
    sub.add_parser("java", help="Obtener el JRE 17 portátil verificado en la unidad del proyecto.")
    sub.add_parser("inventario", help="Generar inventario técnico local sin secretos.")
    for action, description in (
        ("respaldar", "Cierre temporal, captura en frío y arranque del centro completo."),
        ("portable", "Envolver la clave también con frase independiente."),
        ("verificar", "Verificar el cifrado y cada fichero."),
        ("restaurar", "Recuperar en una carpeta privada nueva."),
        ("ensayar", "Restaurar, probar y retirar el entorno descartable."),
    ):
        p = sub.add_parser(action, help=description, allow_abbrev=False)
        p.add_argument("copia")
        if action in ("restaurar", "ensayar", "verificar"):
            p.add_argument(
                "--frase", action="store_true", help="Abrir con frase portable en lugar de DPAPI."
            )
        if action == "restaurar":
            p.add_argument("destino")
        if action == "ensayar":
            p.add_argument("--parte", choices=("todo", "windows", "linux"), default="todo")
    args = parser.parse_args(argv)
    if args.action in ("ver", "guardar"):
        custodia.interactive(args.action)
        return
    if args.action == "java":
        from .java17 import prepare

        prepare()
        return
    if args.action == "inventario":
        from .inventario import report

        report()
        return
    folder = paquete.named("copias", args.copia)
    if args.action == "respaldar":
        from .captura import backup

        backup(args.copia)
        return
    if args.action == "portable":
        paquete.open_backup(folder)
        paquete.portable(folder, password(True))
        print("Clave adicional verificada. Custodiá la frase fuera de este equipo.")
        return
    phrase = password() if args.frase else None
    if args.action == "ensayar":
        from .ensayo import run

        run(args.copia, part=args.parte, phrase=phrase)
        return
    output = paquete.named("restauraciones", args.destino) if args.action == "restaurar" else None
    index = paquete.open_backup(folder, output, phrase)
    print(json.dumps({"archivos": len(index["files"]), "corte_utc": index["metadata"]["cut_utc"]}))
    if output:
        print("Archivos privados recuperados sin sustituir el centro en", output)


if __name__ == "__main__":
    try:
        main()
    except (
        OSError,
        RuntimeError,
        ValueError,
        BadZipFile,
        subprocess.SubprocessError,
        sqlite3.Error,
    ) as exc:
        sys.exit(f"Continuidad detenida. {exc}")
