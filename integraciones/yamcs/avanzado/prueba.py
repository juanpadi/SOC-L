"""Prueba autónoma del transporte. Las solicitudes se rechazan deliberadamente sin ejecutar."""

import base64
import json
import os
import secrets
import subprocess
import time
from contextlib import ExitStack
from pathlib import Path

from integraciones.continuidad import paquete
from integraciones.identidad import admin
from integraciones.ingenieria import decode_tm
from integraciones.ingenieria.ensayo import termico
from integraciones.ingenieria.perfil import check
from integraciones.yamcs.servidor import _ms
from scripts import aceptacion6
from scripts.requisitos import checked_node
from socl.avanzado.acceso import Access

from . import Centro
from .instancia import BASE, ROOT


def browser(folder, names, row):
    values = row["values"] | {
        "Q_" + code: row["quality"].get(code, "GOOD") for code in row["values"]
    }
    (folder / "referencia-yamcs.json").write_text(json.dumps(values), encoding="utf-8")
    env = {k: os.environ[k] for k in ("SystemRoot", "WINDIR", "PATH", "COMSPEC") if k in os.environ}
    env.update(
        {
            k: str(folder)
            for k in ("TEMP", "TMP", "TMPDIR", "HOME", "USERPROFILE", "APPDATA", "LOCALAPPDATA")
        }
    )
    env.update(
        PLAYWRIGHT_BROWSERS_PATH=str(ROOT / ".local/browsers"), NODE_DISABLE_COMPILE_CACHE="1"
    )
    subprocess.run(
        [checked_node(), str(Path(__file__).with_name("ensayo.cjs")), *names],
        cwd=ROOT,
        env=env,
        timeout=150,
        check=True,
        stdin=subprocess.DEVNULL,
    )


def validate_archive(centro, expected):
    packets = centro.api("/api/archive/austral/packets?order=asc&limit=100")["packets"]
    check(len(packets) == len(expected), "Recuento de paquetes incorrecto.")
    for n, (p, row) in enumerate(zip(packets, expected, strict=True), 1):
        check(
            decode_tm(base64.b64decode(p["packet"], validate=True)) == row,
            "Paquete archivado distinto.",
        )
        check(
            p["sequenceNumber"] == n
            and _ms(p["generationTime"]) == row["utc"]
            and _ms(p["receptionTime"]) == row["received"],
            "Ordinal o tiempo de archivo incorrecto.",
        )
    params = centro.api(
        "/api/archive/austral/parameters/Austral6/seq?source=replay&limit=100&order=asc"
    )["parameter"]
    check(
        [int(p["engValue"]["uint32Value"]) for p in params] == [r["seq"] for r in expected],
        "Diferencia en la reproducción de secuencias.",
    )
    alerts = centro.api("/api/archive/austral/alarms?limit=100").get("alarms", [])
    alarms = {a["id"]["name"] for a in alerts}
    check({"/Austral6/TCS_BAT_A", "/Austral6/TCS_BAT_B"} <= alarms, "Faltan alarmas térmicas.")
    print("Archivo y reproducción", len(packets), len(params), sorted(alarms), flush=True)


def validate_ground(centro, rows):
    def get(code):
        record = centro.api("/api/processors/austral/realtime/parameters/Austral6/GND_" + code)
        return int(record["engValue"]["sint64Value"])

    def pulse(ms, contact, service):
        centro.reloj(ms, contact, service)
        time.sleep(0.6)

    t = rows[19]["utc"]
    pulse(t + 20000, False, False)
    check(
        get("LOSS") == 0 and get("STALE") == 1 and get("AGE_MS") == 20000, "Alarma espuria en LOS."
    )
    pulse(t + 20000, True, False)
    check(get("LOSS") == 1 and get("COUNT") == 21, "Pérdida en contacto no visible.")
    centro.entregar(rows[23])
    pulse(t + 20250, True, True)
    check(
        get("LOSS") == 0 and get("GAPS") == 3 and get("COUNT") == 22, "Fallo al recuperar el flujo."
    )
    centro.entregar({**rows[22], "received": t + 21250})
    pulse(t + 21250, True, True)
    actual = [get(key) for key in ("COUNT", "ORDER", "LATE", "DUPLICATES", "GAPS", "AGE_MS")]
    check(actual == [23, 1, 1, 1, 2, 1250], "Contabilidad de tierra errónea.")
    print("Contador, fuera de orden, tardías, duplicados, huecos y edad", actual, flush=True)


def pilot(work, access, names):
    run = secrets.token_hex(6)
    centro = Centro(validation=True)
    centro.home = BASE / "verificacion-yamcs"
    centro.configurar()
    uid = admin.find(names[0])["id"]
    centro.roles(uid, access.resolve(uid, "operador")[1])
    observer = admin.find(names[1])["id"]
    centro.roles(observer, access.resolve(observer, "observador")[1])
    try:
        centro.iniciar(run)
        rows = termico()
        expected = [*rows[:18], rows[17], rows[18], rows[19]]
        for row in expected:
            centro.entregar(row)
        centro.reloj(rows[19]["received"], True, True)
        time.sleep(0.7)
        print("Estado", centro.estado(), flush=True)
        check(centro.estado()["available"], "Enlaces no disponibles.")
        check(centro.estado()["alarms"] >= 2, "Sin aviso térmico.")
        centro._expire = 0
        check(centro.estado()["available"], "Fallo al renovar la sesión del monitor.")
        browser(work, names, rows[19])
        pedidos = centro.solicitudes()
        print("Peticiones autenticadas", [(p["code"], p["args"]) for p in pedidos], flush=True)
        check(len(pedidos) == 4 and all(p["uid"] == uid for p in pedidos), "Pedido no verificable.")
        for req in pedidos:
            centro.confirmar(
                req["id"],
                "Rechazado",
                "Prueba de transporte, sin autoridad de ejecución.",
                True,
                False,
            )
        time.sleep(0.65)
        check(not centro.solicitudes(), "Solicitud ya atendida.")
        centro.reiniciar(run)
        validate_archive(centro, expected)
        commands = centro.api("/api/archive/austral/commands?limit=100")["commands"]
        print("Tras reinicio", centro.estado(), len(commands), flush=True)
        check(len(commands) == 4, "Falta historia tras reinicio.")
        check(all(centro.ultimo(p["id"])["final"] for p in pedidos), "Falta comprobante.")
        check(
            all(
                any(
                    a["name"] == "CommandComplete_Status" and a["value"].get("stringValue") == "NOK"
                    for a in c["attr"]
                )
                for c in commands
            ),
            "Confirmación negativa ausente.",
        )
        validate_ground(centro, rows)
    finally:
        centro.detener()


def main():
    check(aceptacion6.COPY == "127.0.0.5", "Se requiere proveedor aislado.")
    aceptacion6.DESTINATIONS.add(("127.0.0.9", 18090))
    with paquete.temp() as work:
        root = work / "copia"
        paquete.open_backup(paquete.named("copias", "cierre-01"), root)
        with aceptacion6._sandbox(root):
            access = Access(work / "perfiles")
            with ExitStack() as cleanup:
                names = []
                for role in ("operador", "observador"):
                    name = "ensayo-y7-" + secrets.token_hex(5)
                    admin.test_user(name, ["socl-" + role])
                    cleanup.callback(aceptacion6._remove, name)
                    names.append(name)
                pilot(work, access, names)


if __name__ == "__main__":
    main()
