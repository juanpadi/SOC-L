"""Ensayo sintético explícito. Conserva las alertas de validación con test_id propio."""

import collections
import json
import os
import re
import subprocess
import sys
import time
import uuid
from pathlib import Path

if __package__:
    from .control import ENTRADA, buscar
    from .proyeccion import instant, project
else:
    from control import ENTRADA, buscar
    from proyeccion import instant, project

BASE = Path(__file__).resolve().parent
ESPERADAS = {
    6: "110712",
    11: "110711",
    12: "110713",
    14: "110714",
    15: "110715",
    16: "110716",
    17: "110717",
}


def datos(marca):
    estado = {}
    eventos = [json.loads(f) for f in (BASE / "eventos-prueba.jsonl").read_text().splitlines()]
    filas = [project(e, estado, instant(e)) for e in eventos]
    referencia = [json.loads(f) for f in (BASE / "logtest.jsonl").read_text().splitlines()]
    if filas != referencia:
        raise RuntimeError("La proyección cambió. Revisar el contrato antes de publicar.")
    for seq, alerta in enumerate(("INTEGRITY_FAILED", "PROCESS_DOWN", "LINK_UNEXPECTED"), 15):
        filas.append(
            {
                "seq": seq,
                "scenario": "etapa4",
                "archive_id": filas[0]["archive_id"],
                "run_id": marca,
                "socl_stream": "socl.wazuh.v1",
                "socl_signal": alerta,
                "kind": "SOCL HEALTH",
            }
        )
    return "".join(json.dumps({**f, "test_id": marca}, separators=(",", ":")) + "\n" for f in filas)


def probar(marca, publicar):
    cuerpo = datos(marca)
    resultado = subprocess.run(
        ["/var/ossec/bin/wazuh-logtest"],
        text=True,
        input=cuerpo,
        capture_output=True,
        timeout=40,
        check=True,
    )
    reglas = re.findall(r"^\s+id: '(\d+)'", resultado.stdout + resultado.stderr, re.MULTILINE)
    if reglas != [ESPERADAS.get(seq, "110710") for seq in range(1, 18)]:
        raise RuntimeError(f"Reglas inesperadas en wazuh-logtest: {reglas!r}")
    print(json.dumps({"logtest": reglas, "test_id": marca}), flush=True)
    if publicar:
        # Un único append en el canal de ejercicios actual, sin borrar datos previos.
        fd = os.open(ENTRADA, os.O_APPEND | os.O_WRONLY | os.O_NOFOLLOW)
        try:
            lote = cuerpo.encode()
            if os.write(fd, lote) != len(lote):
                raise RuntimeError("Escritura parcial del ensayo.")
        finally:
            os.close(fd)


def comprobar(marca):
    esperadas = collections.Counter(ESPERADAS.items())
    for _ in range(20):
        filas = buscar([{"term": {"data.test_id": marca}}], 20)
        obtenidas = collections.Counter((int(f["data"]["seq"]), f["rule"]["id"]) for f in filas)
        if obtenidas == esperadas:
            print(json.dumps({"test_id": marca, "indexadas": sorted(obtenidas)}))
            return
        time.sleep(1)
    raise RuntimeError(f"No coinciden las alertas del ensayo: {obtenidas!r}")


if __name__ == "__main__":
    if Path("/etc/socl/entorno").read_text().strip() != "SOCL-Lab-v1":
        raise SystemExit("Entorno incorrecto.")
    if sys.argv[1:] == ["logtest"]:
        probar(uuid.uuid4().hex, False)
    elif sys.argv[1:] == ["ensayo"]:
        identificador = uuid.uuid4().hex
        probar(identificador, True)
        comprobar(identificador)
    elif (
        len(sys.argv) == 3
        and sys.argv[1] == "persistencia"
        and re.fullmatch("[a-f0-9]{32}", sys.argv[2])
    ):
        comprobar(sys.argv[2])
    else:
        raise SystemExit(2)
