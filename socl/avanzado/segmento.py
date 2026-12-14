"""Dos procesos desechables sin autoridad, sin escucha y sin persistencia."""

import hmac
import json
import os
import signal
from contextlib import closing, contextmanager
from multiprocessing import get_context

from .archivo import Invalid, canon, check

MAX = 1024 * 1024


def _send(pipe, key, step, result):
    body = canon([step, result])
    check(len(body) + 32 <= MAX, "Mensaje de turno demasiado grande.")
    pipe.send_bytes(hmac.digest(key, body, "sha256") + body)


def _read(pipe, key, step):
    frame = pipe.recv_bytes(MAX)
    if not hmac.compare_digest(hmac.digest(key, frame[32:], "sha256"), frame[:32]):
        raise RuntimeError("Autenticación IPC fallida.")
    number, result = json.loads(frame[32:])
    if number != step:
        raise RuntimeError("Respuesta IPC fuera de secuencia.")
    return result


def space(request):
    from . import nave

    s, env, op, args = request
    if op == "tick":
        events = nave.paso(s, args, env)
    elif op == "fault":
        events = nave.inyectar(s, args)
    elif op in ("tc", "stored"):
        check(op == "stored" or nave.subida(s, env), "Sin recepción de subida.")
        events = nave.ejecutar(s, *args, env)
    else:
        check(op == "read", "Operación desconocida.")
        events = []
    tx = nave.enlace(s, env)
    return [
        s,
        events,
        tx,
        nave.telemetria(s, env) if tx else None,
        nave.calidad(s, env) if tx else {},
    ]


def ground(request):
    env, values, quality, seq, utc = request
    if not env["link"] or env["el"] < 10 or not values:
        return None
    check(env["station"] in ("COR", "USH", "CAN"), "Estación inválida.")
    return dict(seq=seq, utc=utc, received=utc + 250, values=values, quality=quality)


def _worker(pipe, key, role):
    signal.signal(signal.SIGINT, signal.SIG_IGN)
    try:
        for step in range(1, 2**63):
            request = _read(pipe, key, step)
            if request is None:
                break
            try:
                reply = [True, (space if role == "nave" else ground)(request)]
            except ValueError as exc:
                reply = [False, str(exc)]
            _send(pipe, key, step, reply)
    except (EOFError, OSError):
        pass
    finally:
        pipe.close()


class Worker:
    def __init__(self, role):
        self.role = role
        self.child = None

    def start(self):
        if self.child is not None:
            return
        ctx = get_context("spawn")
        self.pipe, remote = ctx.Pipe()
        self.key = os.urandom(32)
        try:
            child = ctx.Process(
                target=_worker,
                name="turno-" + self.role,
                args=(remote, self.key, self.role),
                daemon=True,
            )
            child.start()
        except BaseException:
            self.pipe.close()
            raise
        finally:
            remote.close()
        self.child = child
        self.step = 0

    def call(self, *args):
        self.start()
        self.step += 1
        try:
            _send(self.pipe, self.key, self.step, args)
            if not self.pipe.poll(12):
                raise TimeoutError()
            ok, result = _read(self.pipe, self.key, self.step)
        except (OSError, RuntimeError, EOFError) as exc:
            self.close()
            raise RuntimeError(f"Sin respuesta de {self.role}. Transacción sin confirmar.") from exc
        if not ok:
            raise Invalid(result)
        return result

    def close(self):
        if self.child:
            self.pipe.close()
            self.child.join(1)
            if self.child.is_alive():
                self.child.terminate()
                self.child.join(2)
            self.child.close()
            self.child = None


@contextmanager
def standby():
    """Procesos privados sin libro ni tramas. También se retiran al cancelar la reserva."""
    with closing(Worker("nave")) as vehicle, closing(Worker("enlace")) as link:
        vehicle.start()
        link.start()
        yield vehicle, link
