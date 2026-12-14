"""Ensayo real y aislado con un escenario recién generado en la unidad del proyecto y el puerto 18091."""

import base64
import hashlib
import json
import socket
import time
import urllib.error
from contextlib import closing
from pathlib import Path
from tempfile import TemporaryDirectory

from socl.archive import Archive
from socl.mission import Mission
from socl.paquete import PACKET_SIZE, decode_tm, encode_tm
from tests.test_referencia import REFERENCE, checkpoints

from . import BASE, HOST, _ms, _port, _safe, api, detener, entregar, estado, iniciar, instalar, pid

SHA = "ea15fbdff0a6e694108851b11e08dccd9dfb0e2c8b700c50cc35573d8f1e652d"


def comprobar(test, mensaje):
    if not test:
        raise ValueError(mensaje)


def observar(home):
    packets = api("/api/archive/socl/packets?order=asc&limit=500", home)["packets"]
    data = b"".join(base64.b64decode(p["packet"], validate=True) for p in packets)
    digest = hashlib.sha256(data).hexdigest()
    comprobar(digest == SHA and len(packets) == 180, "El archivo cambió.")
    for p in packets:
        tm = decode_tm(base64.b64decode(p["packet"]))
        comprobar(
            p["sequenceNumber"] == tm["seq"] and _ms(p["generationTime"]) == tm["utc"],
            "Tiempo o secuencia incorrectos.",
        )
    return dict(pid=pid(home), status=estado(home), sha256=digest, count=len(packets))


def verificar(home, raw, before):
    after = observar(home)
    comprobar(
        before["sha256"] == after["sha256"] and before["pid"] != after["pid"],
        "Reinicio sin verificar.",
    )
    comprobar(hashlib.sha256(raw).hexdigest() == SHA, "Se requiere el ejercicio canónico.")
    samples = [decode_tm(raw[i : i + PACKET_SIZE]) for i in range(0, len(raw), PACKET_SIZE)]
    checks = {}
    for name, kind in (("seq", "uint32Value"), ("temp", "doubleValue"), ("mode", "stringValue")):
        rows = api(
            f"/api/archive/socl/parameters/SOCL/{name}?source=replay&limit=500&order=asc", home
        )["parameter"]
        for row, tm in zip(rows, samples, strict=True):
            actual = row["engValue"][kind]
            same = abs(actual - tm[name]) < 1e-9 if name == "temp" else actual == tm[name]
            comprobar(same and _ms(row["generationTime"]) == tm["utc"], f"Diferencia en {name}.")
        checks[name] = {
            "count": len(rows),
            "sample_62": rows[61]["engValue"][kind],
            "last": rows[-1]["engValue"][kind],
        }
    alarms = api("/api/archive/socl/alarms", home)["alarms"]
    comprobar({a["id"]["name"] for a in alarms} == {"/SOCL/temp", "/SOCL/mode"}, "Faltan alarmas.")
    events = [
        dict(name=a["id"]["name"], utc=a["triggerTime"], severity=a["severity"]) for a in alarms
    ]
    privileges = {}
    for user in ("consulta", "estado_socl"):
        u = api("/api/user", home, user)
        comprobar(not u["superuser"], "Cuenta elevada.")
        allowed = set(u["systemPrivileges"])
        comprobar(
            allowed <= {"GetMissionDatabase", "ReadLinks", "ReadAlarms", "ReadEvents"},
            "Privilegios excesivos.",
        )
        comprobar(
            all(p["type"] in {"ReadParameter", "ReadPacket"} for p in u["objectPrivileges"]),
            "Acceso de escritura.",
        )
        privileges[user] = {k: u[k] for k in ("superuser", "systemPrivileges", "objectPrivileges")}
    count = api("/api/mdb/socl/commands?limit=1", home)["totalSize"]
    comprobar(count == 0, "Hay mandos.")
    try:
        api("/api/links/socl", home, None)
    except urllib.error.HTTPError as exc:
        if exc.code != 401:
            raise
    else:
        raise ValueError("Lectura anónima permitida.")
    return dict(
        yamcs="5.14.2",
        before=before,
        after=after,
        replay=checks,
        repeated_timestamps=len(samples) - len({s["utc"] for s in samples}),
        alarms=events,
        privileges=privileges,
        commands=count,
        anonymous_http=401,
    )


def esperar(home, seq):
    for _ in range(40):
        if estado(home)["last_seq"] == seq:
            return
        time.sleep(1)
    raise RuntimeError("El lote no ingresó a tiempo.")


def generar(folder):
    with closing(Mission(Archive(folder), modular=True)) as mission:
        comprobar(list(checkpoints(mission)) == REFERENCE, "El ejercicio cambió.")
        samples = mission.store.rows("tm", 1000)[::-1]
    for tm in samples:
        tm.pop("trace", None)
    raw = b"".join(encode_tm(tm) for tm in samples)
    comprobar(
        hashlib.sha256(raw).hexdigest() == SHA, "Se requiere el ejercicio canónico de etapa 3."
    )
    return raw


def main():
    root = _safe(BASE / "ensayos")
    with socket.socket() as probe:
        probe.bind((HOST, _port(root)))
    root.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(dir=root) as temp:
        home = Path(temp) / "servidor"
        raw = generar(Path(temp) / "simulador")
        instalar(home)
        try:
            iniciar(home)
            entregar(raw[: 62 * PACKET_SIZE], home)
            esperar(home, 62)
            alarms = api("/api/processors/socl/realtime/alarms", home)["alarms"]
            comprobar(len(alarms) == 2, "Faltan alarmas activas.")
            entregar(raw[62 * PACKET_SIZE :], home)
            esperar(home, 180)
            before = observar(home)
            detener(home)
            iniciar(home)
            report = verificar(home, raw, before)
            boots = (home / "yamcs.log").read_bytes().count(b"4 permisos denegados")
            comprobar(boots == 2, "La política no se validó en ambos arranques.")
            report.update(policy_boots=boots, active_alarms_at_62=len(alarms))
            print(json.dumps(report, indent=2))
        finally:
            detener(home)


if __name__ == "__main__":
    main()
