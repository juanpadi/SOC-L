"""Ensayo óptico explícito de interfaces del escenario. Nunca abre una misión existente."""

import argparse
import base64
import hashlib
import json
import os
import subprocess
import threading
import time
from pathlib import Path

from scripts.requisitos import checked_node
from socl.ubicacion import en_unidad_local

from .ejercicio import require, stamp
from .entorno import HERE, ROOT, safe
from .recepcion import estacion, wait_for


def environment():
    temp = (ROOT / ".local/tmp").resolve()
    browsers = (ROOT / ".local/browsers").resolve()
    require(
        en_unidad_local(temp) and en_unidad_local(browsers), "Usá la unidad local del proyecto."
    )
    for name, expected in (
        ("TEMP", temp),
        ("TMP", temp),
        ("TMPDIR", temp),
        ("PLAYWRIGHT_BROWSERS_PATH", browsers),
    ):
        require(
            Path(os.environ.get(name, "")).resolve() == expected,
            "Se requiere scripts\\entorno.cmd local.",
        )


def browser(ground, kind, detail=False):
    current = threading.Event()
    current.set()
    with subprocess.Popen(
        [checked_node(), str(HERE / "visor.cjs")],
        stdin=subprocess.PIPE,
        stdout=subprocess.PIPE,
        stderr=subprocess.DEVNULL,
        creationflags=subprocess.CREATE_NO_WINDOW,
        cwd=ROOT,
    ) as proc:
        timer = threading.Timer(240 if detail else 120, proc.kill)
        timer.start()
        try:
            url = ground.abrir(kind, "ensayo-de-lectura", current.is_set)
            proc.stdin.write(
                (
                    json.dumps(
                        dict(kind=kind, url=url, detail=str(safe(ground._dest)) if detail else None)
                    )
                    + "\n"
                ).encode()
            )
            proc.stdin.flush()
            result = json.loads(proc.stdout.readline(8 << 20))
            current.clear()
            proc.stdin.write(b"revocar\n")
            proc.stdin.flush()
            result.update(json.loads(proc.stdout.readline(4096)))
            require(proc.wait(12) == 0, "Cierre del navegador.")
        finally:
            timer.cancel()
            if proc.poll() is None:
                proc.kill()
    image = base64.b64decode(result.pop("image"), validate=True)
    require(image.startswith(b"\x89PNG\r\n\x1a\n"), "Captura inválida.")
    with safe(ground._dest / (kind + ".png")).open("xb") as fp:
        fp.write(image)
    result["sha256"] = hashlib.sha256(image).hexdigest()
    result["ok"] = bool(
        result["loaded"]
        and (not detail or result.get("journey", {}).get("ok") is True)
        and result["metrics"]
        and result["restricted"] == 403
        and result["revoked"] == 403
    )
    return result


def check(copy, zabbix_only, detail=False):
    from integraciones.ingenieria.ensayo import termico
    from integraciones.ingenieria.perfil import encode_tm

    environment()
    start = time.monotonic()
    report = {"at": stamp(), "profile": "Operations" if zabbix_only else "Cyber Range"}
    with estacion(copia=copy, atendida=False, profesional=True, cyber=not zabbix_only) as ground:
        report["run"] = ground.estado()["run_id"]

        def log(name, result):
            report[name] = result
            print(round(time.monotonic() - start, 1), name, json.dumps(result), flush=True)

        try:
            log("ready", ground.estado()["interfaces"])
            if detail:
                log("cold_s", round(time.monotonic() - start, 3))
                log("base", ground._channel.call("pro-profile"))
                log("ram_base_kib", ground.estado()["recursos"]["pss"])
            rows = iter(termico())
            ground.contexto(
                True, True, "Córdoba", edad=0, sitios={"COR": True, "USH": True, "CAN": True}
            )
            for _ in range(3):
                frame = encode_tm(next(rows))
                require(
                    len(frame) == 954 and ground.transita(frame) == frame,
                    "Retorno íntegro de la TM de ensayo.",
                )
            wait_for(
                lambda: ground.estado()["zabbix"]["metricas"].get("recibidos") == 3,
                "Recepción de prueba en Zabbix.",
            )
            log("received", ground.estado()["paquetes_tm"])
            log("zabbix", browser(ground, "zabbix", detail))
            if not zabbix_only:
                log("fim", ground.pantalla("alterar"))
                require(
                    report["fim"]["regla"] == "550" and not report["fim"]["integra"],
                    "Detección FIM.",
                )
                cold = time.monotonic()
                log("index", ground.preparar_wazuh())
                if detail:
                    log("dashboard_s", round(time.monotonic() - cold, 3))
                    warm = time.monotonic()
                    require(ground.preparar_wazuh()["ready"], "Sin reutilización del visor.")
                    log("recheck_s", round(time.monotonic() - warm, 4))
                require(report["index"]["ready"], "Preparación de Wazuh Dashboard.")
                log("wazuh", browser(ground, "wazuh", detail))
                log("restored", ground.pantalla("restaurar"))
                require(
                    report["restored"]["regla"] == "550" and report["restored"]["integra"],
                    "Restauración FIM.",
                )
                require(report["wazuh"]["ok"], "Wazuh Dashboard.")
            require(report["zabbix"]["ok"], "Zabbix Web.")
            report["ok"] = True
        finally:
            report.setdefault("ok", False)
            report["finished"] = stamp()
            report["resources"] = ground.estado()["recursos"]
            if detail:
                log("completed", ground._channel.call("pro-profile"))
            with safe(ground._dest / "visor.json").open("x", encoding="utf8") as fp:
                json.dump(report, fp, indent=2, ensure_ascii=False, allow_nan=False)
            print("Evidencia en", ground._dest.relative_to(ROOT), flush=True)


if __name__ == "__main__":
    arg = argparse.ArgumentParser(description=__doc__)
    arg.add_argument("--validar-copia", required=True)
    arg.add_argument("--solo-zabbix", action="store_true")
    arg.add_argument(
        "--investigar", action="store_true", help="Verifica vistas, búsquedas y rechazos nativos."
    )
    args = arg.parse_args()
    check(args.validar_copia, args.solo_zabbix, args.investigar)
