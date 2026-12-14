"""Resumen de lectura. La consola no inicia consumidores ni solicita sus credenciales."""

import json
from pathlib import Path
from time import time

REPORT = Path(__file__).resolve().parents[1] / ".local" / "etapa4" / "estado.json"


def status(origin, run_id, file=REPORT):
    if not origin or not run_id:
        return {"error": "Disponible en el escenario modular etapa4"}
    try:
        if file.resolve() != file or not file.is_file() or file.stat().st_nlink != 1:
            raise ValueError()
        with file.open("rb") as stream:
            doc = json.loads(stream.read(16385))
        if not -5 <= time() - doc["observed_at"] / 1000 < 35:
            return {"error": "Pulso del puente vencido"}
        if doc.get("archive_id") != origin or doc.get("run_id") != run_id:
            return {"error": "Esperando el primer corte de esta ejecución"}
        result = {
            "observed_at": int(doc["observed_at"]),
            "sample": int(doc["sample_seq"]),
            "missed": int(doc.get("events_missed", 0)),
            "error": "Entrega a Linux pendiente" if doc.get("error") else None,
        }
        if doc.get("events_error"):
            result["error"] = "Error de lectura de eventos"
        for name in ("yamcs", "wazuh", "zabbix"):
            data = doc.get(name, {})
            public = dict(
                available=data.get("available") is True, connected=data.get("connected") is True
            )
            for key in ("received_at", "last_seq", "input_seq"):
                value = data.get(key)
                if type(value) is int and 0 <= value < 10**14:
                    public[key] = value
            if data.get("error") or name != "yamcs" and doc.get("guest_error"):
                public["error"] = "Sin lectura confirmada"
            result[name] = public
        return result
    except (
        OSError,
        KeyError,
        TypeError,
        AttributeError,
        ValueError,
        RecursionError,
        OverflowError,
    ):
        return {"error": "Sin diagnóstico del puente"}
