"""Aceptación sobre Waitress y Chromium de prueba. Sin acceder a la misión del usuario."""

import argparse
import json
import os
import secrets
import socket
import subprocess
import sys
import tempfile
import threading
from contextlib import closing
from pathlib import Path

from waitress import create_server

from scripts.requisitos import checked_node
from socl.archive import Archive
from socl.mission import Mission
from socl.ubicacion import en_unidad_local
from socl.web import PASSWORD, make_app

ROOT = Path(__file__).resolve().parents[1]
TMP = ROOT / ".local" / "tmp"


def main():
    parser = argparse.ArgumentParser(allow_abbrev=False)
    parser.add_argument("--modular", action="store_true")
    args = parser.parse_args()
    mode = "modular" if args.modular else "clasico"
    captures = ROOT / ".local" / ("capturas-modular" if args.modular else "capturas")
    if not en_unidad_local(ROOT) or TMP.resolve() != TMP or captures.resolve() != captures:
        sys.exit(
            "El ensayo y las capturas requieren carpetas locales en la unidad del proyecto, sin enlaces."
        )
    TMP.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=TMP, prefix="navegador-") as temp, socket.socket() as sock:
        sock.bind(("127.0.0.1", 0))
        port = sock.getsockname()[1]
        with closing(Mission(Archive(Path(temp) / "ensayo"), modular=args.modular)) as mission:
            print(f"Prueba de navegador · {mode}", flush=True)
            accounts = {role: secrets.token_urlsafe(24) for role in ("operador", "observador")}
            for role, password in accounts.items():
                mission.store.set_account(role, role, PASSWORD.hash(password))
            server = create_server(
                make_app(mission, port, scenario="etapa2" if args.modular else "principal"),
                sockets=[sock],
                asyncore_loop_timeout=0.1,
            )
            mission.start()
            thread = threading.Thread(target=server.run, daemon=True)
            thread.start()
            try:
                env = dict(os.environ)
                env.update(
                    TEMP=temp,
                    TMP=temp,
                    TMPDIR=temp,
                    USERPROFILE=temp,
                    HOME=temp,
                    APPDATA=str(Path(temp) / "Roaming"),
                    LOCALAPPDATA=str(Path(temp) / "Local"),
                    PLAYWRIGHT_BROWSERS_PATH=str(ROOT / ".local" / "browsers"),
                    NODE_DISABLE_COMPILE_CACHE="1",
                )
                subprocess.run(
                    [checked_node(), "scripts/acceptance.cjs", str(port), mode],
                    cwd=ROOT,
                    env=env,
                    input=json.dumps(accounts),
                    text=True,
                    check=True,
                    timeout=150,
                )
                mission.store.verify()
                print("Archivo de la prueba verificado. Fin de la misión descartable.")
            finally:
                server.task_dispatcher.shutdown()
                # Cerrar en el hilo de Waitress cuando despierte select() en Windows.
                server.trigger.pull_trigger(server.close)
                thread.join(2)
                if thread.is_alive():
                    raise RuntimeError("El servidor del ensayo no terminó.")


if __name__ == "__main__":
    main()
