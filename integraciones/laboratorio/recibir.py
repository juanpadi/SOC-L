"""Extremo de recepción en SOCL-Lab. Sólo entrada estándar, sin puertos ni mandos."""

import hashlib
import hmac
import json
import os
import re
import sys
import time
from datetime import datetime
from pathlib import Path
from tempfile import NamedTemporaryFile

DEST = Path("/var/lib/socl/entrada")
LIMIT = 1_048_576
IDP_ACTIONS = frozenset(
    (
        "LOGIN LOGIN_ERROR LOGOUT LOGOUT_ERROR CODE_TO_TOKEN_ERROR REFRESH_TOKEN_ERROR "
        "CLIENT_LOGIN_ERROR IDENTITY_PROVIDER_LOGIN_ERROR UPDATE_PASSWORD UPDATE_TOTP "
        "UPDATE_CREDENTIAL REMOVE_CREDENTIAL REMOVE_TOTP"
    ).split()
)
IDP_MAX = 64


def encode(obj):
    return (
        json.dumps(obj, ensure_ascii=True, allow_nan=False, separators=(",", ":")) + "\n"
    ).encode()


def seal(key, doc, direction=b"entrada"):
    data = encode(doc)
    mac = hmac.digest(key, direction + b"\0" + data, "sha256")
    return mac.hex().encode() + b"\n" + data


def verify(key, data, direction=b"entrada"):
    mac, sep, body = data.partition(b"\n")
    if (
        len(key) != 32
        or len(data) > LIMIT
        or not sep
        or not hmac.compare_digest(
            mac, hmac.new(key, direction + b"\0" + body, hashlib.sha256).hexdigest().encode()
        )
    ):
        raise ValueError("Sobre no autenticado.")
    return json.loads(body)


def save(path, obj, mode=0o640):
    with NamedTemporaryFile(dir=path.parent, delete=False) as temp:
        temp.write(encode(obj))
        temp.flush()
        os.fsync(temp.fileno())
    os.chmod(temp.name, mode)
    os.replace(temp.name, path)


def health(state, sample):
    """Confirmar anomalías sostenidas sólo en cortes distintos de una misma ejecución."""
    run = sample["run_id"]
    seq = sample["sample_seq"]
    if run != state.get("run"):
        state.update(run=run, sample=0, health={}, notified=[])
    if seq <= state["sample"]:
        return []
    if seq != state["sample"] + 1:
        state["health"] = {}
    state["sample"] = seq
    v = sample["values"]
    broken = v["integrity_known"] and not v["integrity_ok"]
    failures = {
        k: not v[k] for k in ("control_alive", "nandu_alive", "enlace_alive", "clock_alive")
    }
    failures["motor"] = v["motor_fault"]
    # Tres cortes de la misma dependencia. No sumar fallos alternos de distintos procesos.
    counters = state["health"]
    for key, failed in failures.items():
        counters[key] = min(3, counters.get(key, 0) + 1) if failed and not broken else 0
    link = (
        not broken
        and not any(failures.values())
        and v["snapshot_valid"]
        and v["link_expected"]
        and not v["link_up"]
        and v["link_unexpected_loss"]
    )
    counters["LINK_UNEXPECTED"] = min(3, counters.get("LINK_UNEXPECTED", 0) + 1) if link else 0
    checks = {
        "INTEGRITY_FAILED": (broken, broken),
        "PROCESS_DOWN": (any(failures.values()), any(counters[k] >= 3 for k in failures)),
        "LINK_UNEXPECTED": (link, counters["LINK_UNEXPECTED"] >= 3),
    }
    notified = set(state.get("notified", []))
    result = []
    for signal, (ongoing, confirmed) in checks.items():
        if not ongoing:
            notified.discard(signal)
        elif confirmed and signal not in notified:
            notified.add(signal)
            result.append(
                dict(
                    socl_stream="socl.wazuh.v1",
                    kind="SOCL HEALTH",
                    scenario="etapa4",
                    socl_signal=signal,
                    run_id=run,
                    seq=seq,
                    observed_at=sample["observed_at"],
                    archive_id=sample["archive_id"],
                    exercise=True,
                    event_id=f"{run}/{seq}/{signal}",
                )
            )
    state["notified"] = sorted(notified)
    return result


def identity_signal(state, row, now):
    """Correlacionar sólo cuentas identificadas, en tiempo de evento y tras deduplicar."""
    observed = datetime.fromisoformat(row["observed_at"]).timestamp()
    if not -5 <= now - observed <= 120 or "actor_ref" not in row:
        return
    actor = row["actor_ref"]
    windows = state.setdefault("windows", {})
    if row["idp_action"] == "LOGIN":
        if actor in windows:
            windows[actor]["at"] = []
        return
    if row["idp_action"] != "LOGIN_ERROR":
        return
    if actor not in windows and len(windows) >= 256:
        # Mantener acotada la memoria incluso si hay muchos actores distintos.
        del windows[next(iter(windows))]
    entry = windows.setdefault(actor, {"at": [], "until": 0})
    if observed < entry["until"]:
        return
    times = [t for t in entry["at"] if observed - 120 <= t <= observed]
    times.append(observed)
    if len(times) >= 5:
        row["socl_signal"] = "IDP_AUTH_BURST"
        entry.update(at=[], until=observed + 300)
    else:
        entry["at"] = times


def append_rows(base, rows):
    if rows:
        log = base / "wazuh.jsonl"
        if log.exists() and log.stat().st_size > 8 * LIMIT:
            log.replace(base / "wazuh.1.jsonl")
        with log.open("ab") as fp:
            for row in rows:
                fp.write(encode(row))
            fp.flush()
            os.fsync(fp.fileno())


def receive_identity(base, key, payload, now):
    """Canal separado del estado y las secuencias de la misión."""
    doc = verify(key, payload, b"identidad")
    path = base / ".identidad-cursor"
    state = json.loads(path.read_bytes()) if path.exists() else {"serial": 0, "ids": []}
    serial = doc["serial"]
    checked = doc["checked_at"]
    if (
        doc["schema"] != "socl.keycloak.delivery.v1"
        or type(serial) is not int
        or serial <= state["serial"]
        or abs(now - serial / 1e9) > 30
        or type(checked) is not int
        or not -5 <= now - checked / 1000 <= 30
        or type(doc["ready"]) is not bool
        or not isinstance(doc["events"], list)
        or len(doc["events"]) > IDP_MAX
    ):
        raise ValueError("Pulso de identidad inválido, vencido o repetido.")
    fields = {"socl_stream", "idp_realm", "idp_action", "event_id", "observed_at"}
    state["windows"] = {
        actor: w
        for actor, w in state.get("windows", {}).items()
        if w["until"] >= now - 120 or any(stamp >= now - 240 for stamp in w["at"])
    }
    rows = []
    for row in doc["events"]:
        if (
            not isinstance(row, dict)
            or set(row) not in (fields, fields | {"actor_ref"})
            or row["socl_stream"] != "socl.keycloak.v1"
            or row["idp_realm"] != "socl"
            or row["idp_action"] not in IDP_ACTIONS
            or not re.fullmatch("[0-9a-f]{32}", row["event_id"])
            or not re.fullmatch("[0-9a-f]{32}", row.get("actor_ref", "0" * 32))
            or not re.fullmatch(r"\d{4}-\d\d-\d\dT\d\d:\d\d:\d\d\.\d{3}Z", row["observed_at"])
        ):
            raise ValueError("Proyección de identidad incompatible.")
        if row["event_id"] not in state["ids"]:
            identity_signal(state, row, now)
            rows.append(row)
            state["ids"].append(row["event_id"])
    append_rows(base, rows)
    save(
        base / "keycloak.json",
        dict(schema="socl.keycloak.health.v1", checked_at=checked, ready=doc["ready"]),
    )
    state.update(serial=serial, ids=state["ids"][-4 * IDP_MAX :])
    save(path, state, 0o600)
    return seal(key, dict(serial=serial, accepted=len(rows)), b"acuse-identidad")


def receive(base, key, payload, now):
    doc = verify(key, payload)
    path = base / ".cursor"
    state = json.loads(path.read_bytes()) if path.exists() else {"event": 0, "serial": 0}
    serial = doc["serial"]
    if (
        doc["schema"] != "socl.delivery.v1"
        or type(serial) is not int
        or abs(now - serial / 1e9) > 60
        or serial <= state["serial"]
    ):
        raise ValueError("Entrega repetida o fuera de ventana.")
    origin = doc["archive_id"]
    if state.setdefault("origin", origin) != origin:
        raise ValueError("Origen diferente.")
    rows = []
    for row in doc["events"]:
        seq = row["seq"]
        if (
            row["socl_stream"] != "socl.wazuh.v1"
            or row["exercise"] is not True
            or row["archive_id"] != origin
            or row["event_id"] != f"{origin}/{seq}"
        ):
            raise ValueError("Evento de otro archivo.")
        if seq > state["event"]:
            if seq > state["event"] + 1:
                state["missing"] = state.get("missing", 0) + seq - state["event"] - 1
            rows.append(row)
            state["event"] = seq
    sample = doc["metrics"]
    if sample:
        if sample["archive_id"] != origin or sample["exercise"] is not True:
            raise ValueError("Origen de métricas.")
        if not -5 <= now - sample["values"]["heartbeat"] <= 30:
            raise ValueError("Pulso vencido.")
        rows.extend(health(state, sample))
        save(base / "metricas.json", sample)
    save(base / "yamcs.json", doc["yamcs"])
    append_rows(base, rows)
    state["serial"] = serial
    save(path, state, 0o600)
    receipt = dict(
        serial=serial,
        events=state["event"],
        missing=state.get("missing", 0),
        sample=state.get("sample"),
        received_at=int(now * 1000),
    )
    return seal(key, receipt, b"acuse")


def main():
    import fcntl

    if sys.argv[1:] not in ([], ["--identidad"]):
        raise SystemExit(2)
    handler = receive_identity if sys.argv[1:] else receive
    os.umask(0o027)
    key = Path("/etc/socl/export.key").read_bytes()
    payload = sys.stdin.buffer.read(LIMIT + 1)
    with (DEST / ".lock").open("ab") as lock:
        fcntl.flock(lock.fileno(), fcntl.LOCK_EX)
        sys.stdout.buffer.write(handler(DEST, key, payload, time.time()))


if __name__ == "__main__":
    main()
