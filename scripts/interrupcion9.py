"""Ensayo de pérdida del Hub Essential con salida abrupta de una copia propia."""

import ctypes
import json
import os
import secrets
import subprocess
import sys
import threading
import time
from contextlib import closing
from http.client import HTTPConnection
from multiprocessing import active_children


def worker():
    if (
        os.environ.get("SOCL_VALIDACION_ESSENTIAL", "") == ""
        or len(os.environ["SOCL_VALIDACION_ESSENTIAL"]) != 16
    ):
        raise ValueError("Exclusivo de validación.")
    from socl.campus import __main__ as campus
    from socl.campus.sesion import BASE

    original = campus.serve

    def serve(*a, **kw):
        def interrupt():
            if sys.stdin.readline().strip() == "cortar":
                pids = [p.pid for p in active_children()]
                (BASE / "hijos.json").write_text(json.dumps(pids))
                if sys.stdin.readline().strip() == "ahora":
                    os._exit(31)

        threading.Thread(target=interrupt, daemon=True).start()
        original(*a, **kw)

    campus.serve = serve
    sys.argv = ["campus", "iniciar"]
    campus.main()


def main():
    os.environ["SOCL_VALIDACION_ESSENTIAL"] = key = secrets.token_hex(8)
    from socl.avanzado.archivo import Ledger, check
    from socl.campus import sesion as ss
    from socl.campus.escritorio import connected, spawn

    check(ss.BASE.name == key and not ss.BASE.exists(), "Ámbito ocupado.")
    host = ss.ADDRESS["Essential"]
    origin = ss.origin("Essential")

    def wait(condition):
        start = time.monotonic()
        while not condition():
            check(time.monotonic() - start < 35, "Se agotó la espera.")
            time.sleep(0.15)
        return round(time.monotonic() - start, 2)

    def request(path, data=None, cookie=None, csrf=None, status=200):
        headers = {"Origin": origin, "Content-Type": "application/json"}
        if cookie:
            headers["Cookie"] = cookie
        if csrf:
            headers["X-CSRF"] = csrf
        with closing(HTTPConnection(*host, timeout=6)) as c:
            c.request(
                "GET" if data is None else "POST",
                path,
                None if data is None else json.dumps(data),
                headers,
            )
            response = c.getresponse()
            check(response.status == status, f"HTTP {response.status} en {path}")
            raw = response.read()
            return next(
                (
                    v.split(";")[0]
                    for v in response.headers.get_all("Set-Cookie", [])
                    if v.startswith("turno6=")
                ),
                "",
            ), json.loads(raw) if status == 200 else None

    def login():
        return request("/ingresar", {"ticket": ss.grant(ss.info()).split("=")[-1]})[0]

    handles = []
    kernel = ctypes.windll.kernel32
    kernel.OpenProcess.restype = ctypes.c_void_p
    with closing((ss.ROOT / ".local/tmp" / ("corte-" + key + ".log")).open("xb")) as out:
        process = subprocess.Popen(
            [sys.executable, "-B", "-c", "from scripts.interrupcion9 import worker; worker()"],
            stdin=subprocess.PIPE,
            stdout=out,
            stderr=out,
            text=True,
        )
        try:
            wait(lambda: connected(ss.info()))
            first = ss.info()
            cookie = login()
            _, st = request("/api/state", cookie=cookie)
            request(
                "/api/action",
                {"action": "step", "seconds": 5, "revision": st["revision"]},
                cookie,
                st["csrf"],
            )
            _, old = request("/api/state", cookie=cookie)
            old_ticket = ss.grant(first).split("=")[-1]
            process.stdin.write("cortar\n")
            process.stdin.flush()
            mark = ss.BASE / "hijos.json"
            wait(mark.is_file)
            pids = json.loads(mark.read_text())
            check(len(pids) == 2, "No se identificaron los dos procesos de simulación.")
            for pid in pids:
                handle = ctypes.c_void_p(kernel.OpenProcess(0x100000, False, pid))
                check(bool(handle), "No se obtuvo testigo de proceso.")
                handles.append(handle)
            process.stdin.write("ahora\n")
            process.stdin.flush()
            check(process.wait(timeout=12) == 31, "Salida inesperada.")
            check(not connected(first), "Salud falsa tras corte.")
            check(
                all(kernel.WaitForSingleObject(h, 10000) == 0 for h in handles), "Proceso residual."
            )
            print(
                "Pérdida detectada. Dos hijos finalizados. Pulso retirado tras",
                wait(lambda: not ss.info()),
                "s",
                flush=True,
            )
            process = spawn(["reanudar"])
            elapsed = wait(lambda: connected(ss.info()))
            current = ss.info()
            check(
                current["sid"] != first["sid"] and current["key"] == first["key"],
                "Reanudación inconsistente.",
            )
            request("/api/state", cookie=cookie, status=401)
            request("/ingresar", {"ticket": old_ticket}, status=403)
            _, new = request("/api/state", cookie=login())
            check(
                (new["run"], new["t"], new["last"]) == (old["run"], old["t"], old["last"]),
                "Cambió el registro.",
            )
            print("Reanudación", elapsed, "s. Sesión anterior 401 y pase anterior 403.", flush=True)
        finally:
            if process.poll() is None:
                if ss.info():
                    ss.cancel()
                process.wait(timeout=45)
            for handle in handles:
                kernel.CloseHandle(handle)
        check(not ss.info() and not connected(current), "El puesto no cerró.")
        with closing(Ledger(ss.folder(current["key"]))) as ledger:
            ledger.verify()
            check(ledger.total == new["last"]["seq"], "Total distinto.")
            print("Libro reabierto en T+", new["t"], "con", ledger.total, "recepciones.")


if __name__ == "__main__":
    main()
