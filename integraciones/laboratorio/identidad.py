"""Sonda independiente de la misión y proyección mínima del registro JSON de Keycloak."""

import hashlib
import hmac
import http.client
import json
import re
import time
from contextlib import closing
from datetime import UTC, datetime

from integraciones import conectores

from .linux import BASE, ROOT
from .recibir import IDP_ACTIONS, IDP_MAX

LOG = ROOT / ".local" / "identidad" / "keycloak.log"
CURSOR = BASE / "eventos-identidad.json"
# Sólo la cabecera generada por Keycloak. Nunca buscar campos en el texto de detalles.
HEADER = re.compile(
    r'^type="?([A-Z_]+)"?, realmId="?([A-Za-z0-9._-]+)"?, realmName="?socl"?, '
    r'clientId="?[A-Za-z0-9._:/-]+"?, userId="?([A-Za-z0-9._-]+)"?(?:, |$)'
)
UUID = re.compile(r"[0-9a-f]{8}-(?:[0-9a-f]{4}-){3}[0-9a-f]{12}", re.I)


def ready():
    """Sin proxy, redirecciones, datos de sesión ni acceso a la API administrativa."""
    try:
        with closing(http.client.HTTPConnection("127.0.0.4", 19082, timeout=1)) as conn:
            conn.request("GET", "/health/ready", headers={"Accept": "application/json"})
            response = conn.getresponse()
            if response.status != 200 or response.headers.get_content_type() != "application/json":
                return False
            body = response.read(32769)
            if len(body) <= 32768:
                data = json.loads(body)
                return isinstance(data, dict) and data.get("status") == "UP"
    except (OSError, http.client.HTTPException, ValueError, RecursionError):
        pass
    return False


def tag(key, domain, value):
    return hmac.digest(key, domain + b"\0" + value, hashlib.sha256).hex()[:32]


def project(line, key, file_id, offset):
    obj = json.loads(line)
    if not isinstance(obj, dict) or obj.get("loggerName") != "org.keycloak.events":
        return None
    match = HEADER.match(obj["message"])
    if not match or match[1] not in IDP_ACTIONS:
        return None
    stamp = datetime.fromisoformat(obj["timestamp"])
    if stamp.tzinfo is None:
        raise ValueError("Fecha de identidad sin huso horario.")
    result = {
        "socl_stream": "socl.keycloak.v1",
        "idp_realm": "socl",
        "idp_action": match[1],
        "observed_at": stamp.astimezone(UTC)
        .isoformat(timespec="milliseconds")
        .replace("+00:00", "Z"),
        "event_id": tag(key, b"idp-event", f"{file_id}/{offset}/".encode() + line),
    }
    if UUID.fullmatch(match[3]):
        result["actor_ref"] = tag(key, b"idp-actor", match[3].lower().encode())
    return result


def read_events(key, previous):
    """Conservar posición por generación, incluso al renombrar keycloak.log a .1."""
    if LOG.parent.resolve() != LOG.parent or LOG.parent.is_junction() or LOG.parent.is_symlink():
        raise ValueError("No se admite una carpeta enlazada.")
    rows, marks, invalid = [], dict(previous), 0
    budget = 1_048_576
    for path in (LOG.with_name(LOG.name + ".1"), LOG):
        if not path.exists() or budget <= 0 or len(rows) >= IDP_MAX:
            continue
        with conectores._safe(path).open("rb") as stream:
            first = stream.readline(65537)
            if not first:
                continue
            marker = tag(key, b"idp-file", first)
            size = stream.seek(0, 2)
            offset = marks.get(marker, 0)
            if type(offset) is not int:
                raise ValueError("Cursor de identidad inválido.")
            if abs(offset) > size:
                offset = 0
            stream.seek(abs(offset))
            # Una posición negativa conserva el descarte de una línea sobredimensionada.
            skipping = offset < 0
            while budget > 0 and len(rows) < IDP_MAX:
                start = stream.tell()
                line = stream.readline(65537)
                if not line:
                    break
                budget -= len(line)
                if skipping or len(line) > 65536:
                    if not skipping:
                        invalid += 1
                    skipping = not line.endswith(b"\n")
                    continue
                if not line.endswith(b"\n"):
                    stream.seek(start)
                    break
                try:
                    row = project(line, key, marker, start)
                except (KeyError, ValueError, TypeError, RecursionError, OverflowError):
                    invalid += 1
                    continue
                if row:
                    rows.append(row)
            marks.pop(marker, None)
            marks[marker] = -stream.tell() if skipping else stream.tell()
    return rows, dict(list(marks.items())[-2:]), invalid


def poll(transport):
    status = {"ready": ready(), "checked_at": int(time.time() * 1000)}
    marks = None
    try:
        key = conectores._read(BASE / "canal.key", 32)
        previous = json.loads(conectores._read(CURSOR, 2048)) if CURSOR.exists() else {}
        if not isinstance(previous, dict):
            raise ValueError("Cursor de identidad inválido.")
        rows, marks, invalid = read_events(key, previous)
        if invalid:
            status["invalid"] = invalid
    except (OSError, TypeError, ValueError, OverflowError, RecursionError):
        rows = []
        status["events_error"] = "Registro de identidad sin lectura confirmada"
    receipt = transport(
        {
            "schema": "socl.keycloak.delivery.v1",
            "serial": time.time_ns(),
            "checked_at": status["checked_at"],
            "ready": status["ready"],
            "events": rows,
        },
        identity=True,
    )
    if marks is not None and marks != previous:
        conectores._save(CURSOR, marks)
    return dict(status, accepted=receipt["accepted"])
