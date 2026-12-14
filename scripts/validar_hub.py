"""Aceptación de Essential con Tk, navegador sin interfaz y un libro temporal separado."""

import os
import secrets
import subprocess
import time
import tkinter as tk
from unittest.mock import patch

from scripts.requisitos import checked_node


def main():
    id = secrets.token_hex(8)
    os.environ["SOCL_VALIDACION_ESSENTIAL"] = id
    from contextlib import closing

    from socl.avanzado.archivo import Ledger, check
    from socl.campus import escritorio as ui
    from socl.campus import sesion

    window = tk.Tk()
    window.withdraw()
    capture = []
    view = ui.Desktop(window, capture.append)

    def wait(when, timeout=45):
        end = time.monotonic() + timeout
        while time.monotonic() < end:
            window.update()
            if when():
                return
            time.sleep(0.1)
        raise RuntimeError(view.status.get() + " " + view.note.get())

    def press(key):
        check(str(view.actions[key]["state"]) == "normal", "Botón inactivo " + key)
        view.actions[key].invoke()

    def up():
        wait(lambda: view.ready or not view.job)
        check(view.ready, view.note.get())
        print("Hub listo", sesion.info()["startup"], "s", flush=True)

    def done():
        wait(lambda: not view.job and not sesion.info())
        print(view.note.get(), flush=True)

    try:
        press("diagnosticar")
        press("iniciar")
        up()
        press("abrir")
        check(len(capture) == 1, "No hubo ingreso.")
        subprocess.run(
            [checked_node(), "scripts/hub8.cjs", id],
            input=capture.pop(),
            text=True,
            timeout=125,
            check=True,
        )
        original = sesion.info()["key"]
        press("detener")
        done()
        press("respaldar")
        done()
        with patch.object(ui.simpledialog, "askstring", return_value=original):
            press("recuperar")
        done()
        key = sesion.read(sesion.BASE / "ultimo.local")["key"]
        check(original != key, "Se reutilizó el original.")
        with (
            closing(Ledger(sesion.folder(original))) as a,
            closing(Ledger(sesion.folder(key))) as b,
        ):
            check(
                (a.revision, a.head, a.total) == (b.revision, b.head, b.total)
                and b.state["products"][0]["status"] == "DELIVERED",
                "Corte inconsistente.",
            )
            print("Réplica íntegra", a.revision, a.total, flush=True)
        press("reanudar")
        up()
        press("detener")
        done()
        print("Cierre verificado", id)
    finally:
        if sesion.info():
            sesion.cancel()
            wait(lambda: not sesion.info())
        window.destroy()


if __name__ == "__main__":
    main()
