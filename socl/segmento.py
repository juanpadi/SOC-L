"""SOCL modular. Control → nave → enlace → control, todo en la misma PC."""

import hashlib
import os
import secrets
import signal
from contextlib import ExitStack
from itertools import count
from multiprocessing import get_context

from . import enlace, nandu
from .ipc import Channel, SegmentFault, require
from .paquete import decode_tm, encode_tm

TIMEOUT = 3.0
STARTUP = 15.0


def _state(s):
    require(type(s) is dict and s.keys() == set(nandu.STATE))
    require(type(s["heater"]) is bool and type(s["safe"]) is bool)
    require(type(s["wh"]) in (float, int) and 0 <= s["wh"] <= nandu.CAPACITY_WH)
    require(type(s["temp"]) in (float, int) and -100 <= s["temp"] <= 150)


def _simulate(request):
    require(
        type(request) is dict
        and request.keys() == {"state", "dt", "light", "contact", "command", "sample"}
    )
    _state(request["state"])
    require(type(request["dt"]) is int and 0 <= request["dt"] <= 10)
    require(type(request["light"]) is bool and type(request["contact"]) is bool)
    require(type(request["sample"]) in (bool, type(None)))
    if request["command"] is not None:
        require(request["dt"] == 0 and request["sample"] is not None)
        require(request["command"] in (*nandu.COMMANDS, "HEATER_FAULT"))
    return nandu.simulate(**request)


def _transition(request, state):
    """Comprobar invariantes discretas incluso en los intervalos sin telemetría."""
    _state(state)
    previous = request["state"]
    command = request["command"]
    if request["dt"] == 0:
        require(state["wh"] == previous["wh"] and state["temp"] == previous["temp"])
    heater = {"HEATER_FAULT": True, "ISOLATE": False}.get(command, previous["heater"])
    require(state["heater"] == heater)
    if command == "NOMINAL":
        require(not state["safe"])
    elif command in ("SAFE", "HEATER_FAULT") or previous["safe"]:
        require(state["safe"])
    elif request["dt"] == 0:
        require(not state["safe"])


def _downlink(window, data):
    require((window is None) == (data is None))
    if window is None:
        return None
    require(type(window) is dict and window.keys() == {"seq", "t", "utc", "orbit", "stations"})
    require(type(window["orbit"]) is dict and window["orbit"].keys() == set(enlace.ORBIT))
    sites = window["stations"]
    require(type(sites) is list and len(sites) == 3)
    require(all(type(site) is dict and site.keys() == {"id", *enlace.SITE} for site in sites))
    require([site["id"] for site in sites] == ["COR", "USH", "CAN"])
    require(
        type(data) is dict
        and data.keys()
        == {"mode", "solar", "load", "battery", "voltage", "temp", "heater", "sunlit"}
    )
    sample = enlace.receive(data, window)
    return encode_tm(sample).hex() if sample else None


def _worker(role, control, bus):
    # Sólo el proceso padre gestiona Ctrl+C y el cierre de los dos canales.
    signal.signal(signal.SIGINT, signal.SIG_IGN)
    with control.pipe, bus.pipe:
        try:
            control.send(role, 0, os.getpid())
            for step in count(1):
                if role == "nandu":
                    request = control.read("step", step)
                    state, data = _simulate(request)
                    bus.send("readings", step, data)
                    control.send("state", step, state)
                else:
                    window = control.read("window", step)
                    data = bus.read("readings", step, TIMEOUT)
                    control.send("packet", step, _downlink(window, data))
        except (EOFError, BrokenPipeError):
            return  # El padre cerró el canal al salir.


class Segment:
    """El motor serializa cada ciclo bajo el bloqueo del archivo. No hay reintentos."""

    def __init__(self):
        self.run_id = secrets.token_hex(16)
        self.step = 0
        self.workers = {}
        self.channels = {}
        ctx = get_context("spawn")

        def pair(duplex=True):
            key = secrets.token_bytes(32)
            return tuple(Channel(pipe, key, self.run_id) for pipe in ctx.Pipe(duplex))

        try:
            with ExitStack() as child_ends:
                receiver, sender = pair(False)
                child_ends.enter_context(receiver.pipe)
                child_ends.enter_context(sender.pipe)
                for name, bus in (("nandu", sender), ("enlace", receiver)):
                    parent, child = pair()
                    self.channels[name] = parent
                    child_ends.enter_context(child.pipe)
                    worker = ctx.Process(
                        target=_worker, args=(name, child, bus), name=f"SOCL-{name}", daemon=True
                    )
                    worker.start()
                    self.workers[name] = worker
            for name, worker in self.workers.items():
                require(self.channels[name].read(name, 0, STARTUP) == worker.pid)
        except BaseException as exc:
            self.close()
            if isinstance(exc, (OSError, EOFError, SegmentFault)):
                raise SegmentFault("No se pudo iniciar el segmento local.") from exc
            raise

    def check(self):
        for name, worker in self.workers.items():
            if not worker.is_alive():
                raise SegmentFault(f"El proceso {name} se detuvo.")

    def cycle(self, request, window):
        self.step += 1
        step = self.step
        craft, link = self.channels["nandu"], self.channels["enlace"]
        try:
            craft.send("step", step, request)
            link.send("window", step, window)
            state = craft.read("state", step, TIMEOUT)
            _transition(request, state)
            value = link.read("packet", step, TIMEOUT)
            # Verificación cruzada con el checkpoint, la geometría y el contador del motor.
            # Nunca se publica una lectura reconstruida si falta el paquete del enlace.
            if window is None:
                require(value is None)
                return state, None
            expected = enlace.receive(nandu.readings(state, request["sample"]), window)
            if expected is None:
                require(value is None and request["command"] is None)
                return state, None
            require(type(value) is str)
            raw = bytes.fromhex(value)
            tm = decode_tm(raw)
            require(tm == expected)
            tm["trace"] = {
                "run_id": self.run_id,
                "step": step,
                "packet_sha256": hashlib.sha256(raw).hexdigest(),
            }
            return state, tm
        except (EOFError, OSError, ValueError) as exc:
            raise SegmentFault("Intercambio del segmento interrumpido o inválido.") from exc

    @staticmethod
    def _join(worker):
        worker.join(timeout=1)
        if worker.is_alive():
            worker.terminate()
            worker.join(timeout=2)
        worker.close()

    def close(self):
        # Cerrar primero ambos extremos de control. Intentar cada limpieza aun
        # si un proceso ya terminó de manera anómala.
        with ExitStack() as cleanup:
            for worker in self.workers.values():
                cleanup.callback(self._join, worker)
            for channel in self.channels.values():
                cleanup.callback(channel.pipe.close)
            self.workers.clear()
            self.channels.clear()
