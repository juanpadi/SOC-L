"""Lector de las publicaciones del laboratorio, aislado del archivo de misión."""

import json
import os
import time
from datetime import datetime
from pathlib import Path

from .sender import project, send

SOURCE = Path("/var/lib/socl/entrada")
STATE = Path("/var/lib/socl-zabbix")


def read(path):
    if not path.is_file() or path.is_symlink() or path.stat().st_size > 65536:
        raise ValueError("Publicación ausente o inválida.")
    return json.loads(path.read_bytes())


def write(name, data):
    target = STATE / name
    tmp = STATE / ("." + name)
    tmp.write_text(json.dumps(data) + "\n", newline="\n")
    os.chmod(tmp, 0o644 if name in ("entrada", "yamcs", "keycloak", "sondas") else 0o600)
    tmp.replace(target)


def poll(now, last):
    errors = (KeyError, TypeError, ValueError, OSError, OverflowError, RecursionError)
    # Una sonda vencida no demuestra una caída del proveedor.
    keycloak = 2
    try:
        pulse = read(SOURCE / "keycloak.json")
        if (
            pulse["schema"] == "socl.keycloak.health.v1"
            and type(pulse["ready"]) is bool
            and type(pulse["checked_at"]) is int
            and -5 <= now - pulse["checked_at"] / 1000 <= 45
        ):
            keycloak = int(pulse["ready"])
    except errors:
        pass
    write("keycloak", keycloak)
    updated = None
    try:
        path = SOURCE / "yamcs.json"
        yamcs = read(path)
        stamp = path.stat().st_mtime
        if type(yamcs["available"]) is bool and -5 <= now - stamp < 45:
            updated = int(stamp)
        available = yamcs["available"] is True and updated is not None
    except errors:
        available = False
    write("yamcs", int(available))
    probe = {"bridge": int(updated is not None or keycloak != 2), "yamcs": updated}
    try:
        # Conservar el instante, incluso si luego se detiene el publicador.
        probe["heartbeat"] = read(STATE / "sondas").get("heartbeat")
    except (*errors, AttributeError):
        probe["heartbeat"] = None
    try:
        raw = read(SOURCE / "metricas.json")
        stamp = datetime.fromisoformat(raw["observed_at"])
        if stamp.tzinfo is None or not -5 <= now - stamp.timestamp() <= 30:
            raise ValueError("Publicación vencida.")
        sample = project(raw, stamp.timestamp())
        current = [sample["run_id"], sample["sample_seq"]]
        if last and current[0] == last[0] and current[1] < last[1]:
            raise ValueError("Muestra anterior al último acuse.")
    except errors:
        write("sondas", probe)
        write("entrada", 0)
        return last, "sin muestra válida y reciente"
    probe.update(heartbeat=sample["values"]["heartbeat"], bridge=1)
    write("sondas", probe)
    write("entrada", 1)
    if current != last:
        try:
            send(sample, "SOCL-etapa4", 10051)
        except errors:
            return last, "sin acuse de Zabbix"
        write("acuse.json", current)
    return current, "conectado"


def main():
    path = STATE / "acuse.json"
    last = read(path) if path.exists() else None
    previous = None
    while True:
        last, status = poll(time.time(), last)
        if previous != status:
            print(status, flush=True)
            previous = status
        time.sleep(2)


if __name__ == "__main__":
    main()
