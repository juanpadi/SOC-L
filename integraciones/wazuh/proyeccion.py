"""Decodificación estricta de socl.audit.v1 y correlación previa al envío a Wazuh."""

import re
from datetime import datetime

ID = re.compile("[a-fA-F0-9]{32}")
KINDS = set(
    (
        "INICIO|REINICIO|ENLACE INICIAL|AOS|LOS|ALARMA|ACK|CIERRE|RELOJ|EJERCICIO|INTEGRIDAD|"
        "TC ACEPTADO|TC VERIFICADO|TC FALLIDO|CUENTA|ACCESO|ACCESO FALLIDO|SALIDA|RECHAZO|"
        "SEGMENTO|FALLO IPC|UNKNOWN"
    ).split("|")
)
REASONS = {"role", "revision", "catalog", "no_contact", "interlock", "stopped", "csrf", "unknown"}
SIGNALS = {
    # Señal, umbral, ventana en segundos de reloj real, intervalo sin repetir.
    "ACCESO FALLIDO": ("AUTH_BURST", 5, 120, 300),
    "RECHAZO": ("ROLE_BURST", 3, 60, 300),
    "TC FALLIDO": ("COMMAND_FAILED", 1, 0, 300),
    "FALLO IPC": ("IPC_FAILED", 1, 0, 300),
}
CLASSIFICATION = {
    "ACCESO FALLIDO": ("authentication", "denied"),
    "RECHAZO": ("action", "denied"),
    "TC FALLIDO": ("command", "failed"),
    "FALLO IPC": ("ipc", "failed"),
}


def instant(record):
    stamp = record["observed_at"]
    if not re.fullmatch(r"\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}(?:\.\d{1,6})?Z", stamp):
        raise ValueError("Se requiere UTC en observed_at.")
    return datetime.fromisoformat(stamp).timestamp()


def project(event, state, now):
    """La ventana usa observed_at del evento, nunca mission_ms ni la hora de relectura."""
    t = instant(event)
    origin = event["archive_id"]
    seq, actor, kind = event["seq"], event["actor_ref"], event["kind"]
    if (
        event["schema"] != "socl.audit.v1"
        or event["exercise"] is not True
        or not ID.fullmatch(origin)
        or not ID.fullmatch(actor)
        or event["event_id"] != f"{origin}/{seq}"
        or type(seq) is not int
        or seq < 1
        or type(event["mission_ms"]) is not int
        or kind not in KINDS
        or kind in CLASSIFICATION
        and CLASSIFICATION[kind] != (event["category"], event["outcome"])
        or t > now + 5
    ):
        raise ValueError("Evento incompatible.")
    # JSON plano. No reenviar campos libres ni atributos añadidos por otros productores.
    row = {
        k: event[k]
        for k in (
            "event_id",
            "archive_id",
            "seq",
            "actor_ref",
            "observed_at",
            "mission_ms",
            "exercise",
        )
    }
    row.update(socl_stream="socl.wazuh.v1", kind=kind, socl_signal="NONE")
    if kind == "RECHAZO":
        if event["reason"] not in REASONS:
            raise ValueError("Motivo desconocido.")
        row["reason"] = event["reason"]
    for key, pattern in (("run_id", ID), ("tc_id", r"C[0-9]{5,20}")):
        if key in event and re.fullmatch(pattern, event[key]):
            row[key] = event[key]
    if kind not in SIGNALS or (kind == "RECHAZO" and event["reason"] != "role"):
        return row
    signal, limit, seconds, quiet = SIGNALS[kind]
    if now - t > 120:  # Recuperación de históricos sin alarmas retroactivas.
        return row
    key = signal + ("/" + actor if limit > 1 else "")
    windows = state.setdefault("windows", {})
    values = windows.setdefault(key, {"samples": [], "until": 0})
    if t < values["until"]:
        return row
    times = [v for v in values["samples"] if t - seconds <= v <= t]
    times.append(t)
    if len(times) >= limit:
        row["socl_signal"] = signal
        values.update(samples=[], until=t + quiet)
    else:
        values["samples"] = times
    return row


def expire(state, now):
    """Acotar los actores retenidos a las ventanas relevantes."""
    state["windows"] = {
        k: v
        for k, v in state.get("windows", {}).items()
        if v["until"] >= now - 120 or any(t >= now - 240 for t in v["samples"])
    }
