"""Ensayo comparativo local. Sólo se conservan las capturas de los recorridos válidos."""

import argparse
import os
import secrets
import socket
import subprocess
import sys
import threading
from contextlib import closing
from pathlib import Path
from tempfile import TemporaryDirectory

from waitress import create_server

from austral.preview import HOST, make_preview
from scripts.requisitos import checked_node
from socl.archive import Archive
from socl.mission import Mission
from socl.ubicacion import en_unidad_local
from socl.web import PASSWORD

ROOT = Path(__file__).resolve().parents[1]
TMP = ROOT / ".local" / "tmp"
DEFAULT = ROOT / "austral" / "capturas"
SHOTS = ("acceso", "mision", "historial")


def output_dir(value):
    """Evitar capturas fuera del proyecto, sobre escenarios o a través de enlaces."""
    out = ROOT / value
    if out.resolve() != out or (
        out != DEFAULT and not (out.parent == ROOT / ".local" and out.name.startswith("austral-"))
    ):
        raise argparse.ArgumentTypeError(
            "Usá austral/capturas o una carpeta de prueba como .local/austral-prueba."
        )
    return out


def exercise(variant, stage):
    print(f"Austral {variant.upper()} · servidor y archivo temporales", flush=True)
    with (
        TemporaryDirectory(dir=TMP, prefix=f"revision-{variant}-") as home,
        socket.socket() as sock,
        closing(Mission(Archive(Path(home) / "ensayo"))) as mission,
    ):
        sock.bind((HOST, 0))
        port = sock.getsockname()[1]
        password = secrets.token_urlsafe(24)
        mission.store.set_account("operador", "operador", PASSWORD.hash(password))
        server = create_server(
            make_preview(mission, port),
            sockets=[sock],
            threads=4,
            max_request_body_size=4096,
            max_request_header_size=16384,
            expose_tracebacks=False,
            asyncore_loop_timeout=0.1,
        )
        mission.start()
        thread = threading.Thread(target=server.run, daemon=True)
        thread.start()
        try:
            env = dict(os.environ)
            env.update(
                TEMP=home,
                TMP=home,
                TMPDIR=home,
                USERPROFILE=home,
                HOME=home,
                APPDATA=str(Path(home) / "Roaming"),
                LOCALAPPDATA=str(Path(home) / "Local"),
                PLAYWRIGHT_BROWSERS_PATH=str(ROOT / ".local" / "browsers"),
                NODE_DISABLE_COMPILE_CACHE="1",
            )
            subprocess.run(
                [checked_node(), "austral/probar.cjs", str(port), variant, str(stage)],
                input=password,
                cwd=ROOT,
                env=env,
                check=True,
                text=True,
                timeout=120,
            )
            mission.store.verify()
        finally:
            server.task_dispatcher.shutdown()
            server.trigger.pull_trigger(server.close)
            thread.join(2)
            if thread.is_alive():
                raise RuntimeError("El servidor de revisión no terminó.")


def main():
    parser = argparse.ArgumentParser(
        prog="ProbarAustral.cmd",
        description="Compara las propuestas con tres misiones independientes y descartables.",
    )
    parser.add_argument(
        "--salida",
        type=output_dir,
        default="austral/capturas",
        help="Por defecto austral/capturas. Para desarrollo, .local/austral-prueba.",
    )
    args = parser.parse_args()
    if not en_unidad_local(TMP) or TMP.resolve() != TMP:
        parser.error(
            "La carpeta temporal debe estar en el proyecto, en la unidad del proyecto y sin enlaces."
        )
    TMP.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(dir=TMP, prefix="austral-png-") as directory:
        stage = Path(directory)
        names = {f"{v}-{s}.png" for v in "abc" for s in SHOTS}
        for variant in "abc":
            exercise(variant, stage)
        if {p.name for p in stage.iterdir() if p.is_file()} != names:
            sys.exit("Faltan capturas o hay archivos inesperados en el ensayo.")
        args.salida.mkdir(parents=True, exist_ok=True)
        for name in sorted(names):
            (stage / name).replace(args.salida / name)
    print(f"Las tres variantes pasaron. Nueve capturas de 1600 × 1000 en {args.salida}")


if __name__ == "__main__":
    try:
        main()
    except (OSError, subprocess.SubprocessError) as exc:
        sys.exit(f"Falló la prueba de Austral. {exc}")
