"""Una muestra de sólo lectura por conexión Zabbix sender, en loopback IPv4."""

import json
import re
import socket
import struct
import time

from .plantilla import FIELDS, FLAGS, KEY, META, RATES

HEADER = struct.Struct("<5sII")
MAGIC = b"ZBXD\x01"


def project(raw, observed):
    if (
        raw["schema"] != "socl.metrics.v1"
        or raw["exercise"] is not True
        or not all(re.fullmatch("[a-fA-F0-9]{32}", raw[k]) for k in ("archive_id", "run_id"))
        or type(raw["sample_seq"]) is not int
        or raw["sample_seq"] < 1
        or type(raw["mission_ms"]) is not int
        or raw["values"]["heartbeat"] != int(observed)
    ):
        raise ValueError("Instantánea incompatible.")
    values = {field: raw["values"][field] for field in FIELDS}
    for field, value in values.items():
        types = (int, float) if field in RATES else (int,)
        if type(value) not in types or not 0 <= value < 2**64 or (field in FLAGS and value > 1):
            raise ValueError("Valor incompatible.")
    result = {k: raw[k] for k in (*META, "schema", "exercise", "observed_at")}
    return dict(result, values=values)


def _read(sock, n, deadline):
    data = bytearray()
    while len(data) < n:
        left = deadline - time.monotonic()
        if left <= 0:
            raise TimeoutError("Sin respuesta completa.")
        sock.settimeout(left)
        part = sock.recv(n - len(data))
        if not part:
            raise OSError("Respuesta truncada.")
        data.extend(part)
    return data


def send(sample, host, port):
    """No confirmar el envío ante éxito parcial, trama inválida o corte de conexión."""
    stamp = sample["values"]["heartbeat"]
    item = dict(host=host, key=KEY, value=json.dumps(sample, separators=(",", ":")), clock=stamp)
    seconds, nanos = divmod(time.time_ns(), 1_000_000_000)
    body = json.dumps(
        {"request": "sender data", "data": [item], "clock": seconds, "ns": nanos},
        separators=(",", ":"),
    ).encode()
    deadline = time.monotonic() + 2
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as sock:
        sock.settimeout(2)
        sock.connect(("127.0.0.1", port))
        sock.sendall(HEADER.pack(MAGIC, len(body), 0) + body)
        magic, size, reserved = HEADER.unpack(_read(sock, HEADER.size, deadline))
        if magic != MAGIC or not 0 < size <= 65536 or reserved:
            raise ValueError("Cabecera Zabbix no admitida.")
        reply = json.loads(_read(sock, size, deadline))
    if reply["response"] != "success" or not re.match(
        r"^processed:\s*1;\s*failed:\s*0;\s*total:\s*1(?:;|$)", reply["info"]
    ):
        raise ValueError("El receptor no confirmó la única muestra.")
