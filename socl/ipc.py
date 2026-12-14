"""Canales privados del laboratorio. Un mensaje en vuelo por dirección y por paso."""

import hmac
import json
from dataclasses import dataclass, field
from multiprocessing.connection import Connection

MAX_FRAME = 4096
TAG_SIZE = 32


class SegmentFault(RuntimeError):
    """Falta un proceso, una respuesta está vencida o no pertenece al intercambio."""


def require(condition):
    if not condition:
        raise SegmentFault("Mensaje de segmento inválido.")


def pack(key, run, route, step, payload):
    body = json.dumps(
        ["socl.ipc.v1", run, route, step, payload],
        allow_nan=False,
        sort_keys=True,
        separators=(",", ":"),
    ).encode("ascii")
    require(len(body) + TAG_SIZE <= MAX_FRAME)
    return hmac.digest(key, body, "sha256") + body


def unpack(key, run, route, step, frame):
    require(TAG_SIZE < len(frame) <= MAX_FRAME)
    tag, body = frame[:TAG_SIZE], frame[TAG_SIZE:]
    require(hmac.compare_digest(tag, hmac.digest(key, body, "sha256")))
    try:
        message = json.loads(body.decode("ascii"))
        require(type(message) is list and len(message) == 5)
        # La forma canónica también rechaza claves repetidas, true por 1 y NaN.
        require(frame == pack(key, run, route, step, message[4]))
        return message[4]
    except (ValueError, RecursionError) as exc:
        raise SegmentFault("Formato de mensaje inválido.") from exc


@dataclass
class Channel:
    pipe: Connection
    key: bytes = field(repr=False)
    run: str

    def send(self, route, step, payload):
        self.pipe.send_bytes(pack(self.key, self.run, route, step, payload))

    def read(self, route, step, timeout=None):
        if timeout is not None and not self.pipe.poll(timeout):
            raise SegmentFault("Tiempo de respuesta del segmento agotado.")
        return unpack(self.key, self.run, route, step, self.pipe.recv_bytes(MAX_FRAME))
