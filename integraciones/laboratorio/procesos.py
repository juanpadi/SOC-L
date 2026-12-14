"""Procesos de usuario supervisados por archivos de bloqueo privados del laboratorio."""

import _thread
import asyncio
import json
import msvcrt
import os
import subprocess
import sys
import threading
import time

from integraciones.conectores import _read, _safe, _save

from .linux import BASE, paths
from .puente import READER, run


def running(name):
    lock = _safe(BASE / (name + ".lock"))
    if not lock.exists():
        return False
    with lock.open("r+b") as f:
        try:
            msvcrt.locking(f.fileno(), msvcrt.LK_NBLCK, 1)
        except OSError:
            return True
        msvcrt.locking(f.fileno(), msvcrt.LK_UNLCK, 1)
        return False


def stop(name):
    if not running(name):
        return
    stopfile = _safe(BASE / ("detener-" + name))
    stopfile.touch()
    for _ in range(150):
        if not running(name):
            return
        time.sleep(0.2)
    raise TimeoutError(f"Cierre pendiente de {name}.")


def start(name):
    if running(name):
        return
    _safe(BASE / ("detener-" + name)).unlink(missing_ok=True)
    ready = _safe(BASE / (name + ".pid"))
    ready.unlink(missing_ok=True)
    with _safe(BASE / (name + ".log")).open("wb") as log:
        process = subprocess.Popen(
            [sys.executable, "-B", "-m", "integraciones.laboratorio.procesos", name],
            creationflags=subprocess.CREATE_NO_WINDOW,
            stdin=subprocess.DEVNULL,
            stdout=log,
            stderr=subprocess.STDOUT,
        )
    for _ in range(850 if name == "identidad" else 120):
        if process.poll() is not None:
            raise RuntimeError(
                f"No se inició {name}. Revisá su registro en la unidad del proyecto."
            )
        if ready.exists() and json.loads(_read(ready, 128)) > 0 and running(name):
            return
        time.sleep(0.1)
    raise TimeoutError(f"No se confirmó el inicio de {name}.")


async def relay(client, downstream):
    """Destino fijo en loopback. El alias de navegador no comparte cookies con SOCL."""
    upstream = None

    async def pump(src, dst):
        while chunk := await asyncio.wait_for(src.read(65536), 90):
            dst.write(chunk)
            await dst.drain()
        if dst.can_write_eof():
            dst.write_eof()

    try:
        if downstream.get_extra_info("peername")[0].split(".")[0] != "127":
            return
        source, upstream = await asyncio.wait_for(asyncio.open_connection("127.0.0.1", 18081), 3)
        async with asyncio.TaskGroup() as tasks:
            tasks.create_task(pump(client, upstream))
            tasks.create_task(pump(source, downstream))
    except (OSError, ExceptionGroup):
        pass
    finally:
        downstream.close()
        if upstream:
            upstream.close()


async def support(name):
    # Mantener sólo la distribución explícita mientras sus servicios son necesarios.
    child = subprocess.Popen([*READER, "cat"], stdin=subprocess.PIPE, stdout=subprocess.DEVNULL)
    try:
        async with await asyncio.start_server(relay, "127.0.0.3", 18081, limit=65536) as server:
            await asyncio.sleep(0.3)
            if child.poll() is not None or not server.is_serving():
                raise RuntimeError("No se inició el soporte del huésped.")
            _save(BASE / (name + ".pid"), os.getpid())
            while not (BASE / ("detener-" + name)).exists() and child.poll() is None:
                await asyncio.sleep(1)
    finally:
        child.stdin.close()
        child.wait(timeout=8)


def control():
    from socl.__main__ import main as console

    # El cierre del iniciador local usa el mismo camino de salida que Ctrl+C.
    def guard():
        while not (BASE / "detener-socl").exists():
            time.sleep(0.5)
        _thread.interrupt_main()

    def ready():
        _save(BASE / "socl.pid", os.getpid())
        threading.Thread(target=guard, name="cierre-local", daemon=True).start()

    console(["--modular", "--escenario", "etapa4"], on_listen=ready)


def main(name):
    paths()
    with _safe(BASE / (name + ".lock")).open("a+b") as f:
        f.seek(0)
        msvcrt.locking(f.fileno(), msvcrt.LK_NBLCK, 1)
        if name == "identidad":
            from integraciones.identidad import run as provider

            provider(lambda: _save(BASE / "identidad.pid", os.getpid()), BASE / "detener-identidad")
        elif name == "soporte":
            asyncio.run(support(name))
        elif name == "socl":
            control()
        elif name == "puente":
            _save(BASE / (name + ".pid"), os.getpid())
            run()


if __name__ == "__main__" and sys.argv[1:] in (["soporte"], ["puente"], ["socl"], ["identidad"]):
    main(sys.argv[1])
