"""Sondas sin privilegios. Sólo publican números para las claves fijas del agente."""

import json
import os
import stat
import sys
import time
from pathlib import Path


def valor(path, now):
    # El monitor de Linux reemplaza este entero cada dos segundos. Si se detiene,
    # el último valor 1 no debe seguir contando como comprobación satisfactoria.
    try:
        if path.is_symlink() or not path.is_file():
            return 2
        with path.open("rb") as fp:
            info = os.fstat(fp.fileno())
            if not stat.S_ISREG(info.st_mode) or not -5 <= now - info.st_mtime <= 15:
                return 2
            raw = fp.read(4)
            return int(raw) if raw in (b"0\n", b"1\n") else 2
    except OSError:
        return 2


STATE = Path("/var/lib/socl-zabbix")
SUMMARY = Path("/run/socl-monitor/estado.json")


def recent(path, now, seconds):
    if (
        path.is_symlink()
        or not path.is_file()
        or path.stat().st_size > 8192
        or not -5 <= now - path.stat().st_mtime <= seconds
    ):
        raise ValueError("Resumen ausente o vencido.")
    obj = json.loads(path.read_bytes())
    if not isinstance(obj, dict):
        raise ValueError("Resumen incompatible.")
    return obj


def probe(key, now):
    if key in {"socl.keycloak", "socl.entrada"}:
        return valor(STATE / key.split(".")[1], now)
    try:
        if key == "socl.wazuh":
            info = recent(SUMMARY, now, 45)
            result = info["wazuh"]["connected"]
            if type(result) is bool and -5 <= now - info["checked_at"] / 1000 <= 45:
                return int(result)
            return 2
        output = recent(STATE / "sondas", now, 15)
        if key == "socl.monitor":
            return int(type(output.get("bridge")) is int and output["bridge"] in (0, 1))
        if key == "socl.puente":
            return int(output["bridge"] == 1)
        if key == "socl.demora":
            t = output["heartbeat"]
            return max(0, int(now - t)) if type(t) is int and 0 < t <= now + 5 else -1
        if key == "socl.yamcs" and -5 <= now - output["yamcs"] < 45:
            return valor(STATE / "yamcs", now)
    except (KeyError, TypeError, ValueError, OSError, OverflowError, RecursionError):
        if key in ("socl.monitor", "socl.puente"):
            return 0
        if key == "socl.demora":
            return -1
    return 2


if __name__ == "__main__":
    print(probe(sys.argv[1] if len(sys.argv) == 2 else "socl.keycloak", time.time()))
