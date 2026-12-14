"""Canal de consola del perfil empresarial. Sin puentes de red al dominio."""

import json
import subprocess
import threading
import time

from . import check
from .__main__ import MENU, instancia

CONSULTAS = {"estado", "usuarios", "grupos", "politica", "auditoria", "sesion", "acceso"}
ACCIONES = set(MENU) - {"salir"}


def respuesta(process, action=None):
    if action:
        check(action in ACCIONES | {"salir", "medir"})
        process.stdin.write((action + "\n").encode("ascii"))
        process.stdin.flush()
    result = {}
    while raw := process.stdout.readline(65536):
        item = json.loads(raw)
        check("error" not in item)
        if item.get("cierre"):
            check(action == "salir" and process.wait(40) == 0)
            return dict(cierre=True)
        if item.get("menu"):
            if action:
                check(result.get("operacion") == action and "resultado" in result)
                return result["resultado"]
            return result
        result.update(item)
    raise OSError("El entorno de directorio finalizó.")


class Puesto:
    def __init__(self, ground):
        self.ground = ground
        self.thread = None
        self.stop = threading.Event()
        self.lock = threading.Lock()
        self.busy = threading.Lock()
        self.process = None
        self.public = dict(estado="sin iniciar")

    def status(self):
        with self.lock:
            return self.public.copy()

    def start(self):
        with self.lock:
            check(not self.thread or not self.thread.is_alive(), "Ya hay un directorio en curso.")
            self.public = dict(estado="preparando")
            self.stop.clear()
            self.thread = threading.Thread(target=self._run, name="directorio de aula", daemon=True)
            self.thread.start()
            return self.public.copy()

    def _measure(self, action):
        metrics = respuesta(self.process, "medir")
        event = dict(operacion=action, **metrics)
        report = None
        try:
            if self.ground is not None:
                report = self.ground.directorio(event)
        except (ValueError, RuntimeError, OSError, TimeoutError):
            pass
        with self.lock:
            self.public.update(
                estado="activo",
                muestra=event,
                emitido=report,
                hora=int(time.time() * 1000),
            )

    def _run(self):
        try:
            with instancia() as (process, _):
                with self.busy:
                    boot = respuesta(process)
                    check(
                        boot.get("ca_ajena") == "denegada"
                        and boot.get("nombre_ajeno") == "denegado"
                        and boot.get("interfaces") == ["lo"]
                        and boot.get("ruta_por_defecto") is False,
                        "No se confirmó el aislamiento y la autenticidad del dominio.",
                    )
                    self.process = process
                    self._measure("estado")
                while not self.stop.wait(20):
                    with self.busy:
                        self._measure("estado")
                with self.busy:
                    self.process = None
                    respuesta(process, "salir")
            with self.lock:
                self.public = dict(estado="cerrado")
        except (
            OSError,
            RuntimeError,
            ValueError,
            TimeoutError,
            KeyError,
            subprocess.TimeoutExpired,
        ):
            with self.lock:
                self.process = None
                self.public = dict(estado="no disponible")

    def run(self, action):
        check(isinstance(action, str) and action in ACCIONES, "Operación fuera de catálogo.")
        check(self.busy.acquire(timeout=6), "Hay una operación en curso. Esperá unos segundos.")
        try:
            check(self.process and not self.stop.is_set(), "No hay un directorio activo.")
            before = self.status().get("muestra")
            result = respuesta(self.process, action)
            self._measure(action)
            return dict(before=before, resultado=result, after=self.status())
        finally:
            self.busy.release()

    def close(self):
        with self.lock:
            self.stop.set()
            thread = self.thread
        if thread:
            thread.join(timeout=225)
            check(not thread.is_alive(), "El directorio no confirmó el cierre.")
        return self.status()
