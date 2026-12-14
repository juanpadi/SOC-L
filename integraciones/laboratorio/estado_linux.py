"""Supervisión del huésped. Publica sólo campos operativos, nunca respuestas de API."""

import json
import subprocess
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from recibir import save


def status(name):
    try:
        response = subprocess.run(
            ["/opt/socl/" + name + "/lab.sh", "estado"],
            capture_output=True,
            timeout=15,
            check=False,
        )
        data = json.loads(response.stdout)
        keys = (
            "available",
            "connected",
            "received_at",
            "last_seq",
            "input_seq",
            "version",
            "error",
        )
        return {k: data.get(k) for k in keys}
    except (ValueError, AttributeError, OSError, subprocess.SubprocessError):
        return {"available": False, "connected": False, "error": "Sin diagnóstico del servicio"}


if __name__ == "__main__":
    with ThreadPoolExecutor(max_workers=2) as pool:
        while True:
            services = ["wazuh", "zabbix"]
            summary = dict(zip(services, pool.map(status, services), strict=True))
            summary["checked_at"] = int(time.time() * 1000)
            save(Path("/run/socl-monitor/estado.json"), summary, 0o644)
            time.sleep(8)
