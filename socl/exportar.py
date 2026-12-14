"""Proyección local de bitácora y salud desde una misión detenida."""

import hashlib
import json
import os
import re
import shutil
import sqlite3
from collections import Counter
from datetime import UTC, datetime
from pathlib import Path
from tempfile import TemporaryDirectory

from .archive import Archive, IntegrityFault, encode

# Sólo se proyectan códigos conocidos. El campo libre detail no es una interfaz.
EVENTS = {
    "INICIO": ("mission", "started"),
    "REINICIO": ("mission", "resumed"),
    "ENLACE INICIAL": ("link", "acquired"),
    "AOS": ("link", "acquired"),
    "LOS": ("link", "lost"),
    "ALARMA": ("alarm", "opened"),
    "ACK": ("alarm", "acknowledged"),
    "CIERRE": ("alarm", "closed"),
    "RELOJ": ("clock", "changed"),
    "EJERCICIO": ("exercise", "applied"),
    "INTEGRIDAD": ("integrity", "verified"),
    "TC ACEPTADO": ("command", "accepted"),
    "TC VERIFICADO": ("command", "verified"),
    "TC FALLIDO": ("command", "failed"),
    "CUENTA": ("account", "changed"),
    "ACCESO": ("authentication", "success"),
    "ACCESO FALLIDO": ("authentication", "denied"),
    "SALIDA": ("session", "closed"),
    "RECHAZO": ("action", "denied"),
    "SEGMENTO": ("segment", "started"),
    "FALLO IPC": ("ipc", "failed"),
}
REASONS = ("role", "revision", "catalog", "no_contact", "interlock", "stopped", "csrf")


def archive_ref(archive, escenario):
    return archive.sign("socl.audit.archive.v1", escenario.lower())[:32]


def project_event(archive, row, archive_id):
    kind = row.get("kind")
    if not isinstance(kind, str) or kind not in EVENTS:
        kind = "UNKNOWN"
    category, outcome = EVENTS.get(kind, ("unknown", "unknown"))
    try:
        observed = datetime.fromisoformat(row.get("real"))
    except (TypeError, ValueError) as exc:
        raise IntegrityFault("Fecha real del evento inválida.") from exc
    if observed.tzinfo is None or type(row["utc"]) is not int:
        raise IntegrityFault("El evento requiere la fecha real con zona y la UTC de misión.")
    event = dict(
        schema="socl.audit.v1",
        archive_id=archive_id,
        event_id=f"{archive_id}/{row['seq']}",
        seq=row["seq"],
        observed_at=observed.astimezone(UTC).isoformat().replace("+00:00", "Z"),
        mission_ms=row["utc"],
        exercise=True,
        actor_ref=archive.sign("socl.audit.actor.v1", archive_id, row["actor"])[:32],
        kind=kind,
        category=category,
        outcome=outcome,
        severity=row["severity"] if row["severity"] in ("info", "warn", "critical") else "unknown",
    )
    if kind == "RECHAZO":
        event["reason"] = row["reason"] if row.get("reason") in REASONS else "unknown"
    for key, pattern in (("run_id", r"[0-9a-fA-F]{32}"), ("tc_id", r"C[0-9]{5,}")):
        value = row.get(key)
        if isinstance(value, str) and re.fullmatch(pattern, value):
            event[key] = value
    seq = row.get("tm_seq")
    if type(seq) is int and seq > 0:
        event["tm_seq"] = seq
    return event


def _write(path, records):
    """Un objeto UTF-8 por línea. Calcular la huella sobre los bytes del archivo."""
    digest = hashlib.sha256()
    with path.open("xb") as output:
        for record in records:
            line = (encode(record) + "\n").encode("utf-8")
            output.write(line)
            digest.update(line)
        output.flush()
        os.fsync(output.fileno())
        return {"bytes": output.tell(), "sha256": digest.hexdigest()}


def event_totals(counts):
    return dict(
        failed_logins_total=counts["ACCESO FALLIDO"],
        rejections_total=counts["RECHAZO"],
        command_failures_total=counts["TC FALLIDO"],
        ipc_failures_total=counts["FALLO IPC"],
        unknown_events_total=counts["UNKNOWN"],
    )


def _snapshot(archive, stage, escenario):
    verified_at = archive.verify().replace("+00:00", "Z")
    state = archive.read()
    if "t" not in state or not state.get("tm"):
        raise IntegrityFault("La misión aún no tiene telemetría.")
    archive_id = archive_ref(archive, escenario)
    common = dict(
        archive_id=archive_id,
        exercise=True,
        observed_at=verified_at,
        mission_ms=state["epoch"] + state["t"] * 1000,
    )
    counts = Counter()

    def events():
        # Recorrer toda la bitácora por secuencia, sin el límite del visor HTTP.
        for (body,) in archive.db.execute("SELECT body FROM events ORDER BY seq"):
            event = project_event(archive, json.loads(body), archive_id)
            counts[event["kind"]] += 1
            yield event

    files = {"eventos.jsonl": _write(stage / "eventos.jsonl", events())}
    event_count = state["heads"]["events"][0]
    tm_count = state["heads"]["tm"][0]
    if counts.total() != event_count or state["tm"]["seq"] != tm_count:
        raise IntegrityFault("El lote no coincide con las cabeceras del archivo.")
    pages = archive.db.execute("PRAGMA page_count").fetchone()[0]
    size = archive.db.execute("PRAGMA page_size").fetchone()[0]
    values = dict(
        integrity_ok=1,
        db_bytes=pages * size,
        storage_free_bytes=shutil.disk_usage(stage).free,
        events_total=event_count,
        tm_total=tm_count,
        **event_totals(counts),
        link_up=int(bool(state["link"])),
        tm_age_s=state["t"] - state["tm"]["t"],
        alarm_active=int(state["alarm"] is not None),
    )
    metrics = dict(schema="socl.metrics.v1", **common, values=values)
    files["metricas.json"] = _write(stage / "metricas.json", [metrics])
    manifest = dict(
        schema="socl.export.v1", **common, event_count=event_count, tm_count=tm_count, files=files
    )
    _write(stage / "manifiesto.json", [manifest])
    return manifest


def exportar(archive: Archive, destino: Path, escenario: str) -> dict:
    """Publicar un lote nuevo. El llamador valida las rutas y bloquea la misión."""
    if os.path.lexists(destino):
        raise FileExistsError(f"El destino ya existe. Elegí otro nombre. {destino}")
    destino.parent.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(dir=destino.parent, prefix=".socl-") as tmp:
        stage = Path(tmp) / "lote"
        stage.mkdir()
        with archive.lock:
            if archive.db.in_transaction:
                raise sqlite3.OperationalError("El archivo tiene una transacción en curso.")
            with archive.db:
                # Una sola lectura consistente para verificación, proyección y recuentos.
                archive.db.execute("BEGIN")
                manifest = _snapshot(archive, stage, escenario)
        # Windows rechaza también un destino aparecido durante la escritura.
        stage.rename(destino)
    return manifest
