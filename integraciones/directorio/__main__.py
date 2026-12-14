"""Laboratorio opcional de directorio sin unión ni acceso de red al anfitrión."""

import argparse
import ctypes
import hashlib
import json
import msvcrt
import secrets
import shutil
import subprocess
import time
from contextlib import contextmanager

from . import (
    BASE,
    HERE,
    IMAGE,
    KC,
    PACKAGES,
    check,
    environment,
    linux,
    manifest,
    package,
    prepare,
    private,
    safe,
    signed,
)

SHELL = r"""
set -eu
test "$(cat /etc/socl/entorno)" = SOCL-Lab-v1
test "$(id -u)" = 0 && ! grep -Eq " /mnt/[a-z](/| )" /proc/self/mountinfo || exit 40
umask 077
work=$(mktemp -d /var/tmp/socl-ad.XXXXXXXX)
clean() {
    [[ "$work" == /var/tmp/socl-ad.???????? && ! -L "$work" ]] || exit 45
    rm -rf --one-file-system -- "$work"
}
trap clean EXIT
nice -n 12 timeout --kill-after=10s 2400s unshare --mount --propagation private --net --pid \
    --ipc --uts --fork --kill-child=KILL --mount-proc \
    /usr/bin/python3 -IBu -c "$1" "$work"
"""

MENU = (
    "estado",
    "usuarios",
    "grupos",
    "politica",
    "auditoria",
    "sesion",
    "acceso",
    "rescate",
    "ingresar",
    "revocar",
    "deshabilitar",
    "habilitar",
    "retirar",
    "asignar",
    "interrumpir",
    "recuperar",
    "restaurar",
    "salir",
)

GUIDES = {
    "iam-01": """IAM-01  ·  Privilegios inesperados
Verificá el grupo y el acceso al parte. Retirá el grupo y compará la sesión,
la decisión del parte y la pertenencia en Samba y Keycloak. Volvé a asignarlo.
Conservá ambas decisiones y justificá por qué el token por sí solo no alcanza.""",
    "iam-02": """IAM-02  ·  Sesión persistente
Abrí una sesión, deshabilitá la cuenta y compará esa sesión con un ingreso nuevo.
Revocá antes de habilitar y probá otra vez. Registrá los rechazos y el rescate
de la sesión autorizada. Un HTTP 200 del formulario no acredita autorización.""",
    "iam-03": """IAM-03  ·  Indisponibilidad del directorio
Con la sesión activa interrumpí el DC. Contrastá estado, sesión e ingreso.
Comprobá el rescate local, recuperá el servicio y verificá LDAPS, DNS y acceso.
Distinguí reiniciar de restaurar. La sesión inicial puede seguir inactiva.""",
}


def display(record, indent=""):
    for label, value in record.items():
        name = label.replace("_", " ")
        if isinstance(value, dict):
            print(indent + name.upper())
            display(value, indent + "  ")
        elif isinstance(value, list):
            print(indent + name)
            for item in value:
                print(indent + "  " + str(item))
            if not value:
                print(indent + "  —")
        else:
            text = (
                ("sí" if value else "no")
                if type(value) is bool
                else "sin respuesta"
                if value is None
                else str(value)
            )
            print(f"{indent}{name:27}  {text}")


def prompt():
    print("""
Consulta      estado  usuarios  grupos  politica  auditoria
Identidad     ingresar  sesion  acceso  revocar  deshabilitar  habilitar
Grupo         retirar  asignar
Continuidad   interrumpir  rescate  recuperar  restaurar
Fichas        iam-01  iam-02  iam-03
Cierre        salir""")
    try:
        option = input("Directorio > ").strip().lower()
        while option not in MENU:
            if option in GUIDES:
                print(GUIDES[option])
            option = input("Elegí una operación de la lista > ").strip().lower()
        return option
    except (EOFError, KeyboardInterrupt):
        return "salir"


def resources():
    check(
        shutil.disk_usage(BASE).free >= 6 * (1 << 30),
        "Se requieren 6 GiB libres en la unidad del proyecto.",
    )
    # MEMORYSTATUSEX empieza con DWORD length, DWORD load, DWORDLONG total y disponible.
    state = (ctypes.c_uint64 * 8)()
    state[0] = ctypes.sizeof(state)
    check(
        ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(state))
        and state[2] >= 3 * (1 << 30),
        "Se requieren 3 GiB de memoria física libre.",
    )


@contextmanager
def instancia(interactive=False):
    environment()
    private(safe(BASE))
    resources()
    files = [(IMAGE, linux.HASH), (KC, PACKAGES[0][1])]
    files.extend((package(row), row["SHA256"]) for row in manifest()["packages"].values())
    source = (HERE / "dominio.py").read_text("utf8")
    plan = dict(source=source, files=[(p.stat().st_size, d) for p, d in files])
    command = [
        *linux.WSL,
        "bash",
        "-ec",
        SHELL,
        "directorio",
        (HERE / "aislar.py").read_text("utf8"),
    ]
    with safe(BASE / "instancia.lock").open("ab") as handle:
        msvcrt.locking(handle.fileno(), msvcrt.LK_NBLCK, 1)
        if interactive:
            print(
                "Las operaciones afectan sólo a ensayo-persona y Aula-Consulta. Al salir se descarta el entorno.",
                flush=True,
            )
        process = subprocess.Popen(
            command,
            stdin=subprocess.PIPE,
            stdout=subprocess.PIPE,
            stderr=subprocess.DEVNULL,
            creationflags=subprocess.CREATE_NO_WINDOW,
        )
        try:
            process.stdin.write((json.dumps(plan) + "\n").encode())
            for path, _ in files:
                with path.open("rb") as src:
                    shutil.copyfileobj(src, process.stdin, 1 << 20)
            process.stdin.flush()
            yield process, source
        finally:
            process.stdin.close()
            process.stdout.close()
            process.wait(timeout=210)


def execute(interactive):
    started = time.monotonic()
    result = []
    print("SOCL  ·  DIRECTORIO DE PRÁCTICA    ID.SOCL.TEST", flush=True)
    print("Preparando la raíz Linux privada. El arranque puede tardar algunos minutos.", flush=True)
    with instancia(interactive) as (process, source):
        for line in process.stdout:
            item = json.loads(line)
            if not interactive:
                print(json.dumps(item, ensure_ascii=False), flush=True)
            elif "menu" not in item:
                display(item)
            check("error" not in item, "Se interrumpió la prueba del directorio.")
            if "menu" in item:
                option = prompt() if interactive else "ensayar"
                process.stdin.write((option + "\n").encode("ascii"))
                process.stdin.flush()
            else:
                result.append(dict(item, transcurrido_s=round(time.monotonic() - started, 2)))
        check(process.wait(40) == 0 and result[-1].get("cierre"), "Cierre sin confirmar.")
    report = dict(
        seconds=round(time.monotonic() - started, 2),
        interactive=interactive,
        result=result,
        profile=hashlib.sha256(source.encode()).hexdigest(),
    )
    name = "registro-" + secrets.token_hex(8) + ".json"
    with safe(BASE / name).open("x", encoding="utf8") as f:
        json.dump(report, f, indent=2, ensure_ascii=False)
    print("Registro privado", name, report["seconds"], "s")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "op", choices=("verificar", "procedencia", "preparar", "ensayar", "administrar")
    )
    op = parser.parse_args().op
    if op == "procedencia":
        new = signed()
        check(
            new["packages"] == manifest()["packages"],
            "El índice autenticado cambió. Revisá la versión del lote.",
        )
        print("Firma y paquetes verificados", new["signing_key"], len(new["packages"]))
    elif op == "preparar":
        print("Paquetes preparados en la unidad del proyecto", prepare())
    elif op == "verificar":
        environment()
        for row in manifest()["packages"].values():
            package(row)
        resources()
        print("Imagen, Keycloak, paquetes y capacidad disponibles.")
    else:
        execute(op == "administrar")


if __name__ == "__main__":
    main()
