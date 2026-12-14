"""Punto único de entrada del laboratorio Windows."""

import argparse
import msvcrt
import os
import re
import shutil
import sqlite3
import sys
from contextlib import closing, contextmanager, nullcontext
from getpass import getpass
from pathlib import Path
from tempfile import TemporaryDirectory

from waitress import create_server

from socl.ubicacion import en_unidad_local

from .archive import Archive, IntegrityFault
from .exportar import exportar
from .ipc import SegmentFault
from .mission import Mission
from .observacion import Observador
from .oidc import Provider
from .telemetria import exportar_tm
from .web import ACCOUNT, PASSWORD, make_app

ROOT = Path(__file__).resolve().parents[1]
FILES = ("mission.sqlite", "integrity.key")


def serve(app, on_listen=None, **options):
    if on_listen:
        options["asyncore_loop_timeout"] = 1
    try:
        server = create_server(app, **options)
    except OSError as exc:
        sys.exit(f"No se pudo abrir 127.0.0.1:8765. Revisá si hay otra consola activa. {exc}")
    with closing(server):
        print("SOC-L · ÑANDÚ-1 | Abrí http://127.0.0.1:8765/ | Ctrl+C para detener.", flush=True)
        if on_listen:
            on_listen()
        server.run()


def label(value):
    if not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_-]{0,31}", value) or re.fullmatch(
        r"CON|AUX|PRN|NUL|COM[0-9]|LPT[0-9]", value.upper()
    ):
        raise argparse.ArgumentTypeError(
            "Usá 1 a 32 letras ASCII, dígitos, - o _. Empezá con letra o dígito "
            "y evitá los nombres reservados de Windows."
        )
    return value


def location(*parts):
    directory = ROOT
    for part in (".local", *parts):
        directory /= part
        if directory.is_symlink() or directory.is_junction():
            sys.exit("La carpeta de datos debe estar en el proyecto, sin enlaces.")
    for name in (
        *FILES,
        "instance.lock",
        "mission.sqlite-journal",
        "mission.sqlite-wal",
        "mission.sqlite-shm",
    ):
        item = directory / name
        if item.is_symlink() or item.is_junction() or (item.exists() and item.stat().st_nlink > 1):
            sys.exit("La misión no permite archivos enlazados.")
    return directory


def require_saved(directory):
    if not all((directory / name).is_file() for name in FILES):
        sys.exit(f"No hay una misión completa en {directory}.")


def verified(directory):
    # Archive verifica HMAC, cabeceras y padrón al abrir. No se inicia Mission,
    # que reanudaría el estado y añadiría un evento de reinicio.
    require_saved(directory)
    with closing(Archive(directory)) as archive:
        if archive.db.execute("PRAGMA quick_check").fetchall() != [("ok",)]:
            raise IntegrityFault("El archivo SQLite no superó la comprobación física.")
        state = archive.read()
        if "t" not in state:
            raise IntegrityFault("Falta el estado de la misión.")
        return state


def transfer(source, destination):
    """La llamada conserva el bloqueo del origen hasta publicar el directorio."""
    if destination.exists():
        sys.exit(f"El destino ya existe. Elegí otro nombre. {destination}")
    state = verified(source)
    destination.parent.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(dir=destination.parent, prefix=".socl-") as tmp:
        staged = Path(tmp) / "copia"
        with exclusive(staged):
            for name in FILES:
                shutil.copyfile(source / name, staged / name)
            if verified(staged) != state:
                raise IntegrityFault("El estado de la copia no coincide con el origen.")
        # El mismo volumen permite publicar la copia verificada en un paso.
        # En Windows, rename rechaza un destino creado por un proceso concurrente.
        staged.rename(destination)


@contextmanager
def exclusive(directory):
    local = ROOT / ".local"
    if ROOT == Path(__file__).resolve().parents[1] and (
        directory == local / "mission"
        or directory.is_relative_to(local / "escenarios")
        or directory.is_relative_to(local / "respaldos")
    ):
        from integraciones.continuidad.custodia import private

        private(directory)
    else:
        directory.mkdir(parents=True, exist_ok=True)
    with (directory / "instance.lock").open("a+b") as handle:
        handle.seek(0)
        try:
            msvcrt.locking(handle.fileno(), msvcrt.LK_NBLCK, 1)
        except OSError:
            sys.exit("Ya hay un proceso utilizando la misión. Cerrá la otra consola primero.")
        try:
            yield
        finally:
            handle.seek(0)
            msvcrt.locking(handle.fileno(), msvcrt.LK_UNLCK, 1)


def identities():
    return Provider.configured() if ROOT == Path(__file__).resolve().parents[1] else None


def enroll(archive, name, role):
    provider = identities()
    if provider and provider.reserved(name):
        sys.exit("Nombre reservado para Keycloak. Elegí otra cuenta de emergencia.")
    if not ACCOUNT.fullmatch(name):
        sys.exit("Nombre de 3 a 32 caracteres, empieza con letra, usa a-z, números, . _ -")
    if archive.account(name):
        if input(f"¿Reemplazar la contraseña y asignar rol {role} a {name}? [s/N] ") != "s":
            sys.exit("Cancelado.")
        others = archive.db.execute(
            "SELECT name FROM accounts WHERE role='operador' AND name<>?", (name,)
        )
        if role != "operador" and not any(
            not provider or not provider.reserved(other) for (other,) in others
        ):
            sys.exit("Se debe conservar al menos un operador.")
    while True:
        password = getpass("Contraseña nueva (12 a 256 caracteres, no se muestra): ")
        if 12 <= len(password) <= 256 and password == getpass("Repetí la contraseña: "):
            break
        print("Longitud o confirmación incorrecta.")
    archive.set_account(name, role, PASSWORD.hash(password))
    print("Cuenta guardada.")


def main(argv=None, *, on_listen=None):
    parser = argparse.ArgumentParser(
        prog="Iniciar.cmd",
        description="SOC-L · ÑANDÚ-1",
        allow_abbrev=False,
        epilog="Cerrá la misión antes de respaldar. Para restaurar sin sobrescribir, "
        "usá Iniciar.cmd --recuperar copia-01 --escenario ensayo-01.",
    )
    parser.add_argument(
        "--escenario",
        metavar="NOMBRE",
        type=label,
        help="Abre o crea un escenario independiente. Omitilo para usar la misión principal.",
    )
    group = parser.add_mutually_exclusive_group()
    group.add_argument(
        "--cuenta",
        nargs=2,
        metavar=("NOMBRE", "ROL"),
        help="Registra una cuenta local de emergencia en la misión seleccionada.",
    )
    group.add_argument(
        "--modular",
        action="store_true",
        help="Inicia simulador, enlace y control en tres procesos. Requiere --escenario.",
    )
    group.add_argument(
        "--exportar",
        metavar="LOTE",
        type=label,
        help="Escribe eventos y métricas de la misión detenida en un lote local nuevo.",
    )
    group.add_argument(
        "--exportar-tm",
        metavar="LOTE",
        type=label,
        help="Publica un lote nuevo de paquetes binarios y referencia para ingeniería.",
    )
    group.add_argument("--verificar", action="store_true", help="Verifica la misión detenida.")
    group.add_argument(
        "--respaldo",
        metavar="NOMBRE",
        type=label,
        help="Guarda una copia verificada en un respaldo nuevo.",
    )
    group.add_argument(
        "--recuperar",
        metavar="NOMBRE",
        type=label,
        help="Recupera el respaldo en un --escenario nuevo.",
    )
    args = parser.parse_args(argv)
    if not en_unidad_local(ROOT):
        sys.exit("SOC-L sólo se inicia en la unidad del proyecto.")
    if args.escenario and args.escenario.lower() == "principal":
        parser.error("El nombre principal está reservado. Omití --escenario para abrir esa misión.")
    if args.modular and not args.escenario:
        parser.error("--modular requiere un --escenario independiente de la misión principal.")
    if args.recuperar and not args.escenario:
        parser.error("--recuperar requiere --escenario con un destino nuevo.")
    data = location("escenarios", args.escenario) if args.escenario else location("mission")
    if args.cuenta:
        name, role = args.cuenta
        if not ACCOUNT.fullmatch(name) or role not in ("operador", "observador"):
            parser.error("Usá un nombre de cuenta válido y el rol operador u observador.")
        if role != "operador" and not (data / "mission.sqlite").exists():
            parser.error("La primera cuenta debe ser operador.")
    if args.recuperar:
        source = location("respaldos", args.recuperar)
        require_saved(source)
        with exclusive(source):
            transfer(source, data)
        print("Escenario recuperado y verificado en", data)
        return
    if args.verificar or args.respaldo or args.exportar or args.exportar_tm:
        require_saved(data)
    with exclusive(data):
        if args.respaldo:
            destination = location("respaldos", args.respaldo)
            transfer(data, destination)
            print("Respaldo verificado en", destination)
            print("Contiene la clave de integridad y las cuentas. Protegé la carpeta completa.")
            return
        if args.verificar:
            verified(data)
            print("Archivo verificado en", data)
            return
        if args.exportar or args.exportar_tm:
            if args.exportar_tm:
                destination = location("telemetria", args.exportar_tm)
                publish = exportar_tm
            else:
                destination = location("exportaciones", args.exportar)
                publish = exportar
            with closing(Archive(data)) as archive:
                if archive.db.execute("PRAGMA quick_check").fetchall() != [("ok",)]:
                    raise IntegrityFault("El archivo SQLite no superó la comprobación física.")
                result = publish(archive, destination, args.escenario or "principal")
            if args.exportar_tm:
                print(
                    f"Perfil TM · {result['tm_count']} paquetes · {result['packet_size']} octetos por paquete"
                )
            else:
                print(
                    f"Lote local · {result['event_count']} eventos · {result['tm_count']} muestras"
                )
            print("Exportación guardada en", destination)
            return
        archive = Archive(data)
        with closing(Mission(archive, modular=args.modular)) as mission:
            if mission.segment:
                workers = mission.segment.workers
                print(
                    f"SOC-L modular · {args.escenario} · ejecución {mission.run_id}\n"
                    f"PID control {os.getpid()} · ÑANDÚ-1 {workers['nandu'].pid} · "
                    f"enlace {workers['enlace'].pid}",
                    flush=True,
                )
            first = not archive.db.execute("SELECT 1 FROM accounts LIMIT 1").fetchone()
            if args.cuenta:
                if first and role != "operador":
                    sys.exit("La primera cuenta debe ser operador.")
                enroll(archive, name, role)
                return
            if first:
                print(
                    "Primera ejecución. Creá una cuenta local de emergencia, distinta de la personal."
                )
                name = input("Usuario [operador]: ").strip() or "operador"
                enroll(archive, name, "operador")
            app = make_app(
                mission,
                scenario=args.escenario or "principal",
                provider=identities(),
            )
            mission.start()
            observer = nullcontext()
            if mission.segment:
                output = location("observacion", args.escenario)
                observer = Observador(
                    mission, output, args.escenario, publish_tm=args.escenario.lower() == "etapa4"
                )
                print("Observación local cada 5 s en", output)
            with observer:
                serve(
                    app,
                    on_listen=on_listen,
                    host="127.0.0.1",
                    port=8765,
                    threads=4,
                    max_request_body_size=4096,
                    max_request_header_size=16384,
                    expose_tracebacks=False,
                )


if __name__ == "__main__":
    try:
        main()
    except SegmentFault as exc:
        sys.exit(f"Inicio modular bloqueado. {exc}")
    except FileExistsError as exc:
        sys.exit(str(exc))
    except (IntegrityFault, OSError, sqlite3.Error) as exc:
        sys.exit(f"Inicio bloqueado. Conservá los archivos y revisá la copia de respaldo. {exc}")
    except KeyboardInterrupt:
        print("Consola cerrada.")
