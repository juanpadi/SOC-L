"""Ejercicio canónico en un escenario dedicado y nuevo. Nunca reemplaza una misión."""

import json
import secrets
import socket
import sys
import threading
import time
from contextlib import closing

from waitress import create_server

from integraciones.laboratorio.linux import BASE, paths
from socl.__main__ import exclusive, identities, location
from socl.archive import Archive
from socl.mission import Mission
from socl.observacion import Observador
from socl.web import PASSWORD, make_app
from tests.test_referencia import REFERENCE, checkpoints


def main():
    paths()
    directory = location("escenarios", "etapa4")
    if directory.exists() and any(directory.iterdir()):
        sys.exit("El escenario etapa4 ya existe. Se conserva. Usá Centro.cmd iniciar.")
    credentials = BASE / "acceso-ensayo.json"
    with socket.socket() as sock:
        sock.bind(("127.0.0.1", 8765))
        accounts = {r: secrets.token_urlsafe(24) for r in ("operador", "observador")}
        with credentials.open("x", encoding="utf-8") as out:
            json.dump(accounts, out)
        with exclusive(directory), closing(Mission(Archive(directory), modular=True)) as m:
            for role, password in accounts.items():
                m.store.set_account(role, role, PASSWORD.hash(password))
            server = create_server(
                make_app(m, scenario="etapa4", provider=identities()),
                sockets=[sock],
                asyncore_loop_timeout=1,
                expose_tracebacks=False,
            )
            m.start()
            thread = threading.Thread(target=server.run, daemon=True)
            thread.start()
            try:
                path = location("observacion", "etapa4")
                with Observador(m, path, "etapa4", publish_tm=True) as observer:
                    if not observer.ready.wait(12):
                        raise RuntimeError("No se publicó el primer corte.")
                    for expected, actual in zip(REFERENCE, checkpoints(m), strict=True):
                        if actual != expected:
                            raise ValueError("Cambió la serie de referencia.")
                        print(actual[:3], flush=True)
                        time.sleep(16)
                    m.store.verify()
                    print("180 TM verificadas. Ejercicio en pausa.", flush=True)
                    deadline = time.monotonic() + 1800
                    while not (BASE / "fin-ensayo").exists() and time.monotonic() < deadline:
                        time.sleep(1)
            finally:
                server.close()
                thread.join(3)


if __name__ == "__main__":
    main()
