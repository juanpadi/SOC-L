"""Segmento terrestre aislado. Sólo interviene sobre la sesión desechable."""

import argparse
import json
import os
import re
import secrets
import subprocess
import sys
import tempfile
import time
from getpass import getpass
from pathlib import Path

from .acceso import Operator
from .ejercicio import stamp, verify
from .entorno import BASE, aula, private, safe
from .identidad import CONSOLE, OPERATOR, provider


def names(admin, engineer):
    if admin == engineer or any(
        not re.fullmatch("[a-z][a-z0-9.-]{2,30}", n) or n in (OPERATOR, "admin", "root")
        for n in (admin, engineer)
    ):
        raise ValueError("Se requieren dos identidades nominativas diferentes, en minúsculas.")


def options():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("modo", choices=["validar", "aula"])
    p.add_argument("--copia", default="cierre-01")
    p.add_argument(
        "--ejercicio",
        choices=["libre", "servicio", "red", "integridad", "identidad"],
        default="libre",
    )
    return p.parse_args()


def init(validation):
    if validation:
        return (
            "prueba-admin",
            secrets.token_urlsafe(28),
            "prueba-ingenieria",
            secrets.token_urlsafe(28),
            None,
        )
    if not sys.stdin.isatty():
        raise ValueError("El aula manual requiere una terminal privada.")
    print("Las identidades de esta sesión desaparecen al cerrar. Usá claves de aula exclusivas.")
    admin = input("Cuenta nominativa para administrar identidades > ").strip()
    engineer = input("Cuenta nominativa de ingeniería > ").strip()
    names(admin, engineer)
    pwds = [getpass(f"Clave nueva para {name} > ") for name in (admin, engineer, OPERATOR)]
    if min(map(len, pwds)) < 14 or len(set(pwds)) != 3:
        raise ValueError("Se requieren tres claves distintas de al menos 14 caracteres.")
    return admin, pwds[0], engineer, pwds[1], pwds[2]


def publish(dest, report):
    mode = report["validation"]
    if type(mode) is not bool:
        raise ValueError("Modo de evidencia de aula no válido.")
    data = json.dumps(report, ensure_ascii=False, indent=2, allow_nan=False).encode() + b"\n"
    targets = [
        safe(BASE / ("validacion.json" if mode else "aula.json")),
        safe(BASE / "resultado.json"),
    ]

    def save(path):
        with safe(path).open("xb") as out:
            out.write(data)
            out.flush()
            os.fsync(out.fileno())

    save(dest / "resultado.json")
    for current in targets:
        pending = safe(dest / ("actual-" + current.name))
        save(pending)
        pending.replace(current)


def main():
    args = options()
    validation = args.modo == "validar"
    if validation and args.ejercicio != "libre":
        raise ValueError("Identificá el ejercicio sólo en el modo aula.")
    private(safe(BASE))
    ident = secrets.token_hex(16)
    dest = private(safe(BASE / ident))
    credentials = init(validation)
    start = time.monotonic()
    print("Preparando la copia privada autenticada del aula.", flush=True)
    with tempfile.TemporaryDirectory(dir=BASE, prefix="sesion-") as tmp:
        with aula(args.copia) as channel:
            print(
                "Red sin rutas predeterminadas. Terminal y sondas listas. Iniciando Keycloak.",
                flush=True,
            )
            with provider(Path(tmp), *credentials) as directory:
                operator = Operator(directory)
                if validation:
                    cases = verify(
                        channel, directory, operator, credentials[1], credentials[3], dest
                    )
                else:
                    from .terminal import interactive

                    cases = interactive(channel, directory, operator, args.ejercicio, dest)
    report = dict(
        schema="socl.ground.v1",
        run_id=ident,
        validation=validation,
        measured_at=stamp(),
        cases=cases,
        admin_url=CONSOLE,
        duration_s=round(time.monotonic() - start, 2),
        lab=channel.info,
    )
    publish(dest, report)
    print("Aula cerrada. Registro privado en", dest / "resultado.json")


if __name__ == "__main__":
    try:
        main()
    except (ValueError, RuntimeError, OSError, KeyError, subprocess.SubprocessError) as err:
        sys.exit(
            str(err)
            if isinstance(err, (RuntimeError, ValueError))
            else "No se confirmó la sesión del aula (" + type(err).__name__ + ")."
        )
