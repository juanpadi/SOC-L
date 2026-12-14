"""ÑANDÚ-1 · modelo de entrenamiento autónomo, sin E/S, red ni reloj del anfitrión."""

import hashlib
import json
import math
import re
import struct
import zlib

from .diccionario import ALARMAS, COMANDOS, FALLAS

ACQUISITION_S = 30
PRODUCT_MIB = 48
DOWNLOAD_MIB_S = 2
STORAGE_MIB = 512
CAPACITY_WH = 96.0
CHARGE_EFF = 0.92
DISCHARGE_EFF = 0.94
AUX_DAY_W = 12.0
AUX_STANDBY_W = 1.0
COMMS_IDLE_W = 1.2
COMMS_LINK_W = 4.0
COMMS_FILE_W = 5.0
OBC_IMAGE_W = 2.0
OBC_FILE_W = 1.0
CAMERA_IMAGE_W = 14.0
RESERVE_PCT = 25
SOH_LOSS_PCT_PER_WH = 0.0001
ATTITUDE = {"NADIR": [0.0, 0.0, 0.0], "SUN": [0.0, -55.0, 0.0]}


def inicial():
    """Devuelve estructuras JSON independientes. No exponer este objeto al cliente."""
    return dict(
        clock=0,
        mode="NOMINAL",
        faults=[],
        alarms={},
        actions=0,
        log=[],
        nlog=0,
        wh=CAPACITY_WH * 0.98 * 0.76,
        soh=98.0,
        aux=True,
        pay=True,
        trip=False,
        thermal=dict(BAT=22.0, PACK=21.5, CAM=21.0, OBC=29.0, TX=24.0, PDU=26.0, EXT=10.0),
        sensor="A",
        controls={"BAT": "AUTO", "CAM": "AUTO"},
        isolated={"BAT": False, "CAM": False},
        requests={"BAT": False, "CAM": False},
        reference="NADIR",
        hold=[0.0, 0.0, 0.0],
        angles=[0.0, 0.0, 0.0],
        rates=[0.0, 0.0, 0.0],
        wheel="X",
        lock=60,
        drift=0,
        profile="NORMAL",
        uptime=0,
        resets=0,
        wd_resets=0,
        stall=0,
        boot=0,
        imager=True,
        command_count=0,
        command_tag=0,
        queries=0,
        tx="A",
        rx="A",
        tx_wait=0,
        rx_wait=0,
        switches=0,
        errors=0,
        seq=0,
        frames=0,
        missed=0,
        volume=0,
        task=None,
        products=[],
        captured=0,
        delivered=0,
        aborted=0,
        last_lat=0.0,
        last_lon=0.0,
        verified=0,
        result="NONE",
        product_tag=0,
    )


def _marker(code, args):
    body = json.dumps([code, args], sort_keys=True, separators=(",", ":")).encode()
    return zlib.crc32(body) & 0x7FFFFFFF


def _chunk(name, body):
    return struct.pack(">I", len(body)) + name + body + struct.pack(">I", zlib.crc32(name + body))


def imagen(producto):
    """Miniatura PNG determinista. La escena se obtiene de los metadatos, sin una imagen externa."""
    width, height = 128, 96
    lat, lon = producto["lat"], producto["lon"]
    seed = _marker(producto["id"], [lat, lon, producto["t"]])
    buf = bytearray()
    for j in range(height):
        buf.append(0)
        for i in range(width):
            x, y = i * 0.082 + lat, j * 0.092 + lon
            h = (
                math.sin(x * 0.7 + y * 0.2)
                + math.cos(y * 0.67)
                + 0.35 * math.cos(1.8 * x - 2.5 * y)
            )
            seed = (1664525 * seed + 1013904223) & 0xFFFFFFFF
            noise = (seed >> 28) - 8
            if h < 0:
                color = (22, 81 + int(h * 13), 116 + int(h * 18))
            elif h < 0.09:
                color = (208, 190, 147)
            elif h > 1.6:
                color = (152, 140, 112)
            else:
                color = (76 + int(35 * h), 133 - int(15 * h), 85 - int(13 * h))
            buf.extend(c + noise for c in color)
    return (
        b"\x89PNG\r\n\x1a\n"
        + _chunk(b"IHDR", struct.pack(">IIBBBBB", width, height, 8, 2, 0, 0, 0))
        + _chunk(b"IDAT", zlib.compress(bytes(buf)))
        + _chunk(b"IEND", b"")
    )


def _scene(s, identity, priority, env):
    p = dict(
        id=identity,
        priority=priority,
        size=PRODUCT_MIB,
        sent=0,
        status="STORED",
        lat=round(env["lat"], 5),
        lon=round(env["lon"], 5),
        t=s["clock"],
    )
    p["digest"] = hashlib.sha256(imagen(p)).hexdigest()
    s["products"].append(p)
    s.update(last_lat=p["lat"], last_lon=p["lon"], captured=s["captured"] + 1)


def _product(s, identity):
    return next((p for p in s["products"] if p["id"] == identity), None)


def _free(s):
    return STORAGE_MIB - sum(p["size"] for p in s["products"])


def _event(s, events, kind, detail, severity="info"):
    event = dict(kind=kind, detail=detail, severity=severity)
    events.append(event)
    s["nlog"] += 1
    s["log"].append(dict(event, t=s["clock"], seq=s["nlog"]))
    del s["log"][:-64]


def _automatic(s, events, detail):
    s["actions"] += 1
    _event(s, events, "FDIR", detail, "warn")


def _alarm(s, events, code, condition):
    previous = s["alarms"].get(code)
    active = bool(previous and previous["active"])
    if active == condition:
        return
    severity, detail = ALARMAS[code]
    if condition:
        s["alarms"][code] = dict(
            active=True, ack=False, severity=severity, detail=detail, t=s["clock"]
        )
        _event(s, events, "ALARMA", code + " · " + detail, severity)
    else:
        previous.update(active=False, cleared=s["clock"])
        _event(s, events, "RECUPERACION", code + " · condición despejada")


def inyectar(s, code):
    """Entrada exclusiva del instructor. La causa física no se publica en el registro operativo."""
    if code not in FALLAS or code in s["faults"]:
        raise ValueError("Falla no disponible o ya presente.")
    if code == "STORE_FULL":
        if s["task"] or _free(s) < PRODUCT_MIB:
            raise ValueError("Se requiere espacio y ausencia de actividades.")
        i = 0
        while _free(s) >= PRODUCT_MIB:
            i += 1
            name = f"RES{i:04}"
            if not _product(s, name):
                _scene(s, name, 1, dict(lat=0.0, lon=0.0))
    elif code == "BATTERY_LOW":
        s["wh"] = min(s["wh"], 0.23 * _capacity(s))
    elif code == "PROCESS_HANG":
        s["imager"] = False
    s["faults"].append(code)
    return []


def _capacity(s):
    return CAPACITY_WH * s["soh"] / 100


def _soc(s):
    return 100 * s["wh"] / _capacity(s)


def _cpu(s):
    if s["mode"] == "OFF":
        return "OFF"
    if s["boot"]:
        return "BOOT"
    if "CPU_HANG" in s["faults"]:
        return "STALLED"
    return "RUN"


def _path(s, chain, branch):
    return branch == "B" or chain + "_LOSS" not in s["faults"]


def enlace(s, env):
    """Disponibilidad de bajada. La cobertura y selección de estación son responsabilidad de tierra."""
    return bool(env["link"] and _cpu(s) == "RUN" and _path(s, "TX", s["tx"]))


def subida(s, env):
    return bool(env["link"] and _cpu(s) == "RUN" and _path(s, "RX", s["rx"]))


def _reference(s):
    return ATTITUDE.get(s["reference"], s["hold"])


def _pointing(s):
    return math.dist(_reference(s), s["angles"])


def _jam(s):
    return s["wheel"] == "X" and "WHEEL_JAM" in s["faults"]


def _attitude(s):
    target = _reference(s)
    for i, angle in enumerate(s["angles"]):
        speed = min(2.0, max(-2.0, 0.22 * (target[i] - angle)))
        if i == 0 and _jam(s):
            speed = 0.65 if angle < 65 else 0.0
        if s["mode"] == "OFF":
            speed = 0.0
        s["rates"][i] = speed
        s["angles"][i] = angle + speed
    locked = _pointing(s) <= 4 and s["mode"] != "OFF"
    s["lock"] = s["lock"] + 1 if locked else 0
    s["drift"] = s["drift"] + 1 if _jam(s) and not locked else 0


def _incidence(s):
    roll, pitch, yaw = s["angles"]
    return min(90.0, math.hypot(0.85 * roll, 0.4 * (pitch + 55), 0.2 * yaw))


def _active(s):
    return s["task"]["state"] if s["task"] else "IDLE"


def _camera(s):
    return s["mode"] == "NOMINAL" and s["pay"]


def _ready(s, env):
    return (
        _camera(s)
        and s["imager"]
        and _cpu(s) == "RUN"
        and env["sunlit"]
        and s["reference"] == "NADIR"
        and s["lock"] >= 3
        and not _jam(s)
        and -10 <= s["thermal"]["CAM"] <= 45
        and _free(s) >= PRODUCT_MIB
        and _soc(s) >= RESERVE_PCT
    )


def _probes(s):
    value = s["thermal"]["BAT"]
    return {"A": value + (16 if "SENSOR_BIAS" in s["faults"] else 0), "B": value + 0.12}


def _regulate(s):
    for heater, minimum, maximum in (("BAT", 6, 11), ("CAM", 0, 6)):
        value = _probes(s)[s["sensor"]] if heater == "BAT" else s["thermal"]["CAM"]
        mode = s["controls"][heater]
        request = mode == "ON" or (
            mode == "AUTO" and (value < minimum or (value < maximum and s["requests"][heater]))
        )
        s["requests"][heater] = bool(
            request and not s["isolated"][heater] and s["mode"] != "OFF" and value < 40
        )


def _current(s, axis):
    if s["mode"] == "OFF":
        return 0.0
    if axis in "XR" and s["wheel"] != axis:
        return 0.0
    if axis == "X" and _jam(s):
        return 0.65
    return 0.06 + abs(s["rates"]["XYZ".find(axis) if axis != "R" else 0]) * 0.05


def auxiliary_watts(enabled, sunlit):
    """El canal sigue energizado en espera, salvo inhibición o disparo de protección."""
    return (AUX_DAY_W if sunlit else AUX_STANDBY_W) if enabled else 0.0


def energy_delta(terminal_watts, seconds):
    """Potencia positiva al descargar. El resultado firmado se suma al acumulador en Wh."""
    efficiency = CHARGE_EFF if terminal_watts < 0 else 1 / DISCHARGE_EFF
    return -terminal_watts * seconds * efficiency / 3600


def _power(s, env):
    on = s["mode"] != "OFF"
    possible = 24 * math.cos(math.radians(_incidence(s))) if env["sunlit"] else 0.0
    panels = (possible, possible * (0.15 if "PANEL_DEGRADED" in s["faults"] else 1))
    bat = (s["requests"]["BAT"] or "HEATER_STUCK" in s["faults"]) and not s["isolated"]["BAT"]
    busy = _active(s)
    loads = dict(
        PDU=1.0,
        OBC=4.0 + OBC_IMAGE_W * (busy == "IMAGING") + OBC_FILE_W * (busy == "SENDING"),
        COMMS=COMMS_IDLE_W
        + COMMS_LINK_W * enlace(s, env)
        + COMMS_FILE_W * (busy == "SENDING" and enlace(s, env)),
        ADCS=1.1 + 12 * sum(_current(s, a) for a in "XYZR"),
        AUX=auxiliary_watts(s["aux"] and not s["trip"] and s["mode"] == "NOMINAL", env["sunlit"]),
        BAT=38.0 * bat,
        CAM=22.0 * s["requests"]["CAM"],
        PAY=8.0 + CAMERA_IMAGE_W * (busy == "IMAGING") if _camera(s) else 0.0,
    )
    if not on:
        loads = {k: 0.0 for k in loads}
    net = sum(panels) - sum(loads.values())
    # Potencia en los bornes, limitada por la capacidad de carga y descarga para el próximo segundo.
    discharge = max(
        -(_capacity(s) - s["wh"]) * 3600 / CHARGE_EFF, min(-net, s["wh"] * 3600 * DISCHARGE_EFF)
    )
    return panels, loads, net, discharge


def _integrate(s, env):
    _, load, _, discharge = _power(s, env)
    change = energy_delta(discharge, 1)
    s["soh"] = max(50.0, s["soh"] - abs(change) * SOH_LOSS_PCT_PER_WH)
    s["wh"] = min(_capacity(s), max(0.0, s["wh"] + change))
    # Nodos térmicos de primer orden. El radiador y la carcasa acoplan las temperaturas.
    t = s["thermal"]
    radiative = t["EXT"] - 10
    targets = {
        "EXT": (12 if env["sunlit"] else -22) + 0.045 * sum(load.values()),
        "BAT": 21
        + 0.38 * radiative
        + 1.31 * load["BAT"]
        + 0.08 * (t["PACK"] - 21)
        + 0.013 * abs(discharge),
        "PACK": t["BAT"] * 0.93 + 0.07 * t["PDU"],
        "CAM": 12 + 0.49 * radiative + load["PAY"] * 0.95 + load["CAM"] * 1.25,
        "OBC": 14 + 0.28 * radiative + load["OBC"] * 3.5,
        "PDU": 19 + 0.3 * radiative + 0.16 * sum(load.values()),
        "TX": 15 + 0.38 * radiative + 1.9 * load["COMMS"],
    }
    for (key, value), tau in zip(targets.items(), (140, 105, 29, 85, 92, 105, 78), strict=True):
        t[key] += (value - t[key]) * (1 - math.exp(-1 / tau))


def _pause(s, events, release=False):
    job = s["task"]
    if not job:
        return
    if job["state"] == "IMAGING":
        s["result"] = "ABORTED"
        s["aborted"] += 1
        release = True
        _event(s, events, "PAYLOAD", "Adquisición interrumpida · " + job["id"], "warn")
    elif job["state"] == "SENDING":
        s["result"] = "PAUSED"
        job["state"] = "PAUSED"
        p = _product(s, job["id"])
        p["status"] = "PARTIAL" if p["sent"] else "STORED"
        _event(s, events, "PAYLOAD", "Transferencia suspendida · " + job["id"], "warn")
    if release:
        s["task"] = None


def _payload(s, env, events):
    job = s["task"]
    if not job or job["state"] == "PAUSED":
        return
    if job["state"] == "IMAGING":
        if not _ready(s, env):
            _pause(s, events)
            return
        job["remain"] -= 1
        if not job["remain"]:
            _scene(s, job["id"], job["priority"], env)
            s["result"] = "STORED"
            _event(s, events, "PAYLOAD", "Escena almacenada · " + job["id"])
            s["task"] = None
    else:
        if (
            not enlace(s, env)
            or not env.get("receiver", True)
            or s["mode"] != "NOMINAL"
            or not s["imager"]
        ):
            _pause(s, events)
            return
        p = _product(s, job["id"])
        n = min(DOWNLOAD_MIB_S, p["size"] - p["sent"])
        p["sent"] += n
        s["volume"] += n
        if p["sent"] == p["size"]:
            s["verified"] += 1
            if hashlib.sha256(imagen(p)).hexdigest() != p["digest"]:
                s["result"] = "CORRUPT"
                p.update(status="STORED", sent=0)
                _event(s, events, "PAYLOAD", "Huella no coincidente · " + p["id"], "critical")
            else:
                p["status"] = "DELIVERED"
                s["delivered"] += 1
                s["result"] = "DELIVERED"
                _event(s, events, "PAYLOAD", "Entrega verificada · " + p["id"])
            s["task"] = None


def _safe(s, events, automatic=True):
    if s["mode"] != "NOMINAL":
        return
    s["mode"] = "SAFE"
    s["reference"] = "SUN"
    s["lock"] = 0
    _pause(s, events)
    for heater, control in s["controls"].items():
        if control == "ON":
            s["controls"][heater] = "AUTO"
    if automatic:
        _automatic(s, events, "Entrada en SAFE · cargas no esenciales inhibidas")


def _reboot(s, events):
    _safe(s, events, False)
    s.update(boot=10, resets=s["resets"] + 1, profile="RECOVERY", uptime=0, stall=0, imager=True)
    for code in ("CPU_HANG", "PROCESS_HANG"):
        if code in s["faults"]:
            s["faults"].remove(code)


def _avionics(s, events):
    if s["mode"] == "OFF":
        if _soc(s) < 5:
            return
        s["mode"] = "SAFE"
        _reboot(s, events)
        _automatic(s, events, "Restablecimiento de alimentación · arranque de recuperación")
    if s["boot"]:
        s["boot"] -= 1
        if not s["boot"]:
            _event(s, events, "OBC", "Arranque completado en modo seguro")
    else:
        s["uptime"] += 1
        if _cpu(s) == "STALLED":
            s["stall"] += 1
        if s["stall"] >= 10:
            s["wd_resets"] += 1
            _automatic(s, events, "Watchdog · reinicio tras 10 s sin latido")
            _reboot(s, events)
    for chain in ("TX", "RX"):
        key = chain.lower()
        wait = key + "_wait"
        broken = not _path(s, chain, s[key])
        s[wait] = s[wait] + 1 if broken else 0
        if s[wait] == 1:
            s["errors"] += 1
        if s[wait] >= 15:
            s[key] = "B"
            s[wait] = 0
            s["switches"] += 1
            _automatic(s, events, "Continuidad · " + chain + " transferida a B")


def _fdir(s, events, env):
    def hysteresis(key, value, limit, clear):
        return value > limit or (s["alarms"].get(key, {}).get("active", False) and value > clear)

    if "AUX_SHORT" in s["faults"] and s["aux"] and not s["trip"] and s["mode"] == "NOMINAL":
        s["trip"] = True
        s["aux"] = False
        _automatic(s, events, "Distribución · apertura automática del canal auxiliar")
    probes = _probes(s)
    a, b = probes["A"], probes["B"]
    _alarm(s, events, "TCS_DISAGREE", abs(a - b) > 5)
    _alarm(s, events, "TCS_HOT", hysteresis("TCS_HOT", probes[s["sensor"]], 42, 37))
    _alarm(s, events, "PAY_HOT", hysteresis("PAY_HOT", s["thermal"]["CAM"], 45, 40))
    _alarm(s, events, "EPS_LOW", hysteresis("EPS_LOW", -_soc(s), -RESERVE_PCT, -35))
    if env["sunlit"]:
        _alarm(s, events, "EPS_ARRAY", "PANEL_DEGRADED" in s["faults"])
    _alarm(s, events, "EPS_TRIP", s["trip"])
    hold = s["alarms"].get("ADCS_TRACK", {}).get("active") and s["lock"] < 3
    _alarm(s, events, "ADCS_TRACK", bool(s["drift"] >= 5 or hold))
    _alarm(s, events, "OBC_PROCESS", not s["imager"])
    _alarm(s, events, "OBC_WATCHDOG", s["stall"] >= 5)
    _alarm(s, events, "COMMS_PATH", bool(s["tx_wait"] or s["rx_wait"]))
    _alarm(s, events, "OBC_SPACE", _free(s) < PRODUCT_MIB)
    if any(a["active"] and a["severity"] == "critical" for a in s["alarms"].values()):
        _safe(s, events)
    if s["wh"] <= 0 and s["mode"] != "OFF":
        _pause(s, events)
        s["mode"] = "OFF"
        _automatic(s, events, "Corte por reserva agotada")


def paso(s, dt, env):
    """Avance de 1 a 5 s con entorno constante y t de fin. Integración interna a 1 s."""
    if type(dt) is not int or not 1 <= dt <= 5:
        raise ValueError("Paso fuera de 1..5 segundos.")
    events = []
    for i in range(dt):
        s["clock"] = env["t"] - dt + i + 1
        _avionics(s, events)
        _attitude(s)
        _regulate(s)
        _integrate(s, env)
        _fdir(s, events, env)
        _payload(s, env, events)
        if s["clock"] % 5 == 0 and _cpu(s) == "RUN":
            s["seq"] += 1
            if env["link"]:
                if enlace(s, env):
                    s["frames"] += 1
                else:
                    s["missed"] += 1
    return events


def telemetria(s, env):
    """Una imagen de ingeniería. El receptor la publica únicamente si enlace() es verdadero."""
    panels, loads, net, bat = _power(s, env)
    soc = _soc(s)
    voltage = 12.0 + 0.047 * soc - 0.003 * bat
    bus = 12.0 if s["mode"] != "OFF" else 0.0
    demand = sum(loads.values())
    data = dict(
        EPS_WH=s["wh"],
        EPS_SOH=s["soh"],
        EPS_CAPACITY=_capacity(s),
        EPS_SOC=soc,
        EPS_VOLTAGE=voltage,
        EPS_CURRENT=bat / voltage,
        EPS_BUS_V=bus,
        EPS_BUS_A=demand / bus if bus else 0.0,
        EPS_SUNLIT=bool(env["sunlit"]),
        EPS_PANEL_A=panels[0],
        EPS_PANEL_B=panels[1],
        EPS_ARRAY_I_A=panels[0] / 20,
        EPS_ARRAY_I_B=panels[1] / 20,
        EPS_SOLAR=sum(panels),
        EPS_LOAD=demand,
        EPS_NET=net,
        EPS_BAT_W=bat,
        EPS_SHUNT=max(0.0, net + bat),
        EPS_AUX_ON=bool(loads["AUX"]),
        EPS_PAY_ON=bool(loads["PAY"]),
        EPS_AUX_TRIP=s["trip"],
    )
    data.update({"EPS_W_" + key: value for key, value in loads.items()})
    probes = _probes(s)
    data.update(
        TCS_BAT_A=probes["A"],
        TCS_BAT_B=probes["B"],
        TCS_SENSOR=s["sensor"],
        TCS_DELTA=abs(probes["A"] - probes["B"]),
    )
    data.update({"TCS_" + k: v for k, v in s["thermal"].items() if k != "BAT"})
    for branch in ("BAT", "CAM"):
        prefix = "TCS_" + branch
        data[prefix + "_MODE"] = s["controls"][branch]
        data[prefix + "_CMD"] = s["requests"][branch]
        data[prefix + "_ON"] = bool(loads[branch])
        data[prefix + "_ISO"] = s["isolated"][branch]
    cpu = _cpu(s)
    data.update(
        ADCS_MODE=s["reference"],
        ADCS_TRACK=_pointing(s) <= 4 and s["lock"] >= 3,
        ADCS_ERROR=_pointing(s),
        ADCS_SUN_VALID=bool(env["sunlit"]),
        ADCS_SUN_ANGLE=_incidence(s),
        ADCS_STAR_VALID=cpu == "RUN" and max(map(abs, s["rates"])) < 1.5,
        ADCS_GYRO_OK=s["mode"] != "OFF",
        ADCS_WHEEL=s["wheel"],
        ADCS_LOCK_S=s["lock"],
    )
    for i, axis in enumerate(("ROLL", "PITCH", "YAW")):
        data["ADCS_" + axis] = s["angles"][i]
        data["ADCS_GYRO_" + "XYZ"[i]] = s["rates"][i]
    for i, axis in enumerate("XYZR"):
        current = _current(s, axis)
        data["ADCS_I_" + axis] = current
        data["ADCS_RPM_" + axis] = (
            0.0
            if not current or (axis == "X" and _jam(s))
            else 950.0 + i * 150 - 240 * s["rates"][i % 3]
        )
    activity = _active(s)
    ram = (
        89.0
        + 12 * s["imager"]
        + 35 * (activity == "IMAGING")
        + 19 * (activity == "SENDING")
        + len(s["products"])
    )
    data.update(
        OBC_MODE=s["mode"],
        OBC_STATE=cpu,
        OBC_BOOT=s["profile"],
        OBC_UPTIME=s["uptime"],
        OBC_RESETS=s["resets"],
        OBC_WATCHDOG=s["stall"],
        OBC_WD_COUNT=s["wd_resets"],
        OBC_CPU=100.0
        if cpu == "STALLED"
        else 18.0
        + 33 * (activity == "IMAGING")
        + 21 * (activity == "SENDING")
        + 9 * enlace(s, env),
        OBC_RAM=ram,
        OBC_RAM_FREE=256.0 - ram,
        OBC_FS=cpu == "RUN",
        OBC_PAY_PROC=s["imager"] and cpu == "RUN",
        OBC_TM_PROC=cpu == "RUN",
        OBC_CAPACITY=STORAGE_MIB,
        OBC_USED=STORAGE_MIB - _free(s),
        OBC_FREE=_free(s),
        OBC_LOG_COUNT=s["nlog"],
        OBC_TC_COUNT=s["command_count"],
        OBC_TC_TAG=s["command_tag"],
        OBC_QUERIES=s["queries"],
    )
    for channel in ("TX", "RX"):
        for side in ("A", "B"):
            data["COMMS_" + channel + "_" + side] = _path(s, channel, side)
    job = s["task"] or {}
    item = _product(s, job.get("id"))
    sent = item["sent"] if item else 0
    data.update(
        COMMS_TX=s["tx"],
        COMMS_RX=s["rx"],
        COMMS_UP=subida(s, env),
        COMMS_DOWN=enlace(s, env),
        COMMS_QUALITY=min(100.0, max(0.0, 40.0 + 0.7 * env["el"])) if enlace(s, env) else 0.0,
        COMMS_RATE=float(DOWNLOAD_MIB_S) if activity == "SENDING" and enlace(s, env) else 0.0,
        COMMS_BUFFER=float(PRODUCT_MIB - sent) if item else 0.0,
        COMMS_TM_SEQ=s["seq"],
        COMMS_SENT=s["frames"],
        COMMS_MISSED=s["missed"],
        COMMS_ERRORS=s["errors"],
        COMMS_SWITCHES=s["switches"],
        COMMS_VOLUME=s["volume"],
    )
    data.update(
        PAY_STATE="OFF" if activity == "IDLE" and not _camera(s) else activity,
        PAY_READY=_ready(s, env) and not s["task"],
        PAY_CAPTURED=s["captured"],
        PAY_DELIVERED=s["delivered"],
        PAY_ABORTED=s["aborted"],
        PAY_ONBOARD=len(s["products"]),
        PAY_PENDING=sum(p["status"] != "DELIVERED" for p in s["products"]),
        PAY_PRIORITY=job.get("priority", 0),
        PAY_REMAIN_S=job.get("remain", 0),
        PAY_SENT=sent,
        PAY_SCENE_LAT=s["last_lat"],
        PAY_SCENE_LON=s["last_lon"],
        PAY_VERIFIED=s["verified"],
        PAY_RESULT=s.get("result", "NONE"),
        PAY_TAG=s.get("product_tag", 0),
    )
    active, ack = 0, 0
    for i, code in enumerate(ALARMAS):
        record = s["alarms"].get(code, {})
        data["FDIR_" + code] = bool(record.get("active"))
        if record.get("active"):
            active |= 1 << i
        if record.get("ack"):
            ack |= 1 << i
    data.update(
        FDIR_EVENTS=s["actions"],
        FDIR_ACTIVE=active.bit_count(),
        FDIR_MASK=active,
        FDIR_ACK_MASK=ack,
        FDIR_UNACK=sum(not a["ack"] for a in s["alarms"].values()),
    )
    return {
        key: round(value, 5) if isinstance(value, float) else value for key, value in data.items()
    }


def calidad(s, env):
    """Excepciones a GOOD. La antigüedad en tierra se calcula en el receptor."""
    result = {}
    if not env["sunlit"]:
        result["ADCS_SUN_ANGLE"] = "INVALID"
    if not env["link"]:
        result["COMMS_QUALITY"] = "INVALID"
    if not s["captured"]:
        result.update(PAY_SCENE_LAT="INVALID", PAY_SCENE_LON="INVALID")
    probes = _probes(s)
    if abs(probes["A"] - probes["B"]) > 5:
        result.update(TCS_BAT_A="SUSPECT", TCS_BAT_B="SUSPECT")
    return result


def _require(ok, message):
    if not ok:
        raise ValueError(message)


def validar(code, args):
    """Valida la lista cerrada de operaciones, sin convertir tipos ni aceptar claves extra."""
    _require(isinstance(code, str) and code in COMANDOS, "Telecomando no definido.")
    spec = COMANDOS[code]["args"]
    _require(
        type(args) is dict and args.keys() == spec.keys(),
        "Argumentos faltantes o ajenos al comando.",
    )
    for field, p in spec.items():
        x = args[field]
        kind = p["kind"]
        if kind == "enum":
            ok = type(x) is str and x in p["choices"]
        elif kind == "str":
            ok = type(x) is str and bool(re.fullmatch(p["pattern"], x))
        elif kind == "bool":
            ok = type(x) is bool
        elif kind == "int":
            ok = type(x) is int and p["min"] <= x <= p["max"]
        else:
            ok = False
        _require(ok, "Valor inválido para " + p["label"] + ".")


def comprobar(s, code, args, env):
    """Enclavamientos de vuelo, además de la autorización y ventana gestionadas en tierra."""
    validar(code, args)
    _require(_cpu(s) == "RUN", "Computadora no disponible.")
    if code == "SYS_MODE":
        _require(args["mode"] != s["mode"], "La nave ya está en ese modo.")
        if args["mode"] == "NOMINAL":
            _require(
                _soc(s) >= 35 and _probes(s)[s["sensor"]] <= 37 and s["thermal"]["CAM"] <= 40,
                "Reserva o temperaturas fuera de margen de retorno.",
            )
            _require(not _jam(s) and s["lock"] >= 3, "Seguimiento inestable.")
            _require(
                not any(
                    a["severity"] == "critical" and (a["active"] or not a["ack"])
                    for a in s["alarms"].values()
                ),
                "Persisten alarmas críticas o falta su reconocimiento.",
            )
    elif code == "EPS_CHANNEL":
        if args["channel"] == "PAY":
            _require(not s["task"], "Hay una tarea reservada.")
        if args["enabled"]:
            _require(s["mode"] == "NOMINAL", "Carga no esencial inhibida en modo seguro.")
            _require(not (args["channel"] == "AUX" and s["trip"]), "Protección enclavada.")
    elif code in ("TCS_ISOLATE", "TCS_HEATER"):
        h = args["heater"]
        _require(not s["isolated"][h], "Canal aislado físicamente.")
        if args.get("mode") == "ON":
            _require(s["thermal"][h] < 30 and s["mode"] == "NOMINAL", "Encendido manual inhibido.")
    elif code in ("ADCS_MODE", "ADCS_WHEEL"):
        _require(_active(s) != "IMAGING", "Adquisición en curso.")
        if code == "ADCS_MODE":
            _require(
                not _jam(s) and (s["mode"] == "NOMINAL" or args["mode"] == "SUN"),
                "Referencia incompatible con el estado de actitud.",
            )
        else:
            _require(
                args["wheel"] != "X" or "WHEEL_JAM" not in s["faults"],
                "Prueba de rueda no conforme.",
            )
    elif code in ("OBC_RESTART", "OBC_REBOOT"):
        _require(_active(s) in ("IDLE", "PAUSED"), "Actividad en curso.")
    elif code == "COMMS_SELECT":
        _require(
            _active(s) != "SENDING" and _path(s, args["chain"], args["side"]),
            "Cadena ocupada o continuidad no conforme.",
        )
    elif code == "PAY_ACQUIRE":
        _require(not s["task"] and _ready(s, env), "Condiciones de adquisición no satisfechas.")
        _require(not _product(s, args["id"]), "Identificador de producto en uso.")
    elif code == "PAY_DOWNLINK":
        p = _product(s, args["id"])
        _require(
            p and p["status"] in ("STORED", "PARTIAL"), "Producto no disponible para descarga."
        )
        _require(
            enlace(s, env) and s["mode"] == "NOMINAL" and s["imager"],
            "Sin bajada o proceso disponible.",
        )
        _require(
            not s["task"] or (_active(s) == "PAUSED" and s["task"]["id"] == args["id"]),
            "Tarea incompatible con la descarga.",
        )
    elif code == "PAY_DELETE":
        _require(not s["task"], "Archivo reservado por una actividad.")
        p = _product(s, args["id"])
        _require(
            p
            and p["status"] == "DELIVERED"
            and p["digest"] == hashlib.sha256(imagen(p)).hexdigest(),
            "Se requiere una entrega verificada.",
        )
    elif code == "PAY_STOP":
        _require(s["task"], "No hay una actividad pendiente.")
    elif code == "FDIR_ACK":
        a = s["alarms"].get(args["alarm"])
        _require(a and not a["ack"], "Alarma inexistente o ya reconocida.")


def ejecutar(s, code, args, env):
    comprobar(s, code, args, env)
    events = []
    if code == "SYS_QUERY":
        s["queries"] += 1
    elif code == "SYS_MODE":
        if args["mode"] == "SAFE":
            _safe(s, events, False)
        else:
            s.update(mode="NOMINAL", reference="NADIR", lock=0)
    elif code == "EPS_CHANNEL":
        s[args["channel"].lower()] = args["enabled"]
    elif code == "TCS_ISOLATE":
        s["isolated"][args["heater"]] = True
        s["controls"][args["heater"]] = "OFF"
    elif code == "TCS_HEATER":
        s["controls"][args["heater"]] = args["mode"]
    elif code == "TCS_SELECT":
        s["sensor"] = args["sensor"]
    elif code == "ADCS_MODE":
        s.update(reference=args["mode"], hold=s["angles"].copy(), lock=0)
    elif code == "ADCS_WHEEL":
        s.update(wheel=args["wheel"], lock=0)
    elif code == "OBC_RESTART":
        s["imager"] = True
        if "PROCESS_HANG" in s["faults"]:
            s["faults"].remove("PROCESS_HANG")
    elif code == "OBC_REBOOT":
        _reboot(s, events)
    elif code == "COMMS_SELECT":
        key = args["chain"].lower()
        if s[key] != args["side"]:
            s["switches"] += 1
        s[key] = args["side"]
    elif code == "PAY_ACQUIRE":
        s.update(result="IMAGING", product_tag=_marker(args["id"], {}))
        s["task"] = dict(
            state="IMAGING", id=args["id"], priority=args["priority"], remain=ACQUISITION_S
        )
    elif code == "PAY_DOWNLINK":
        p = _product(s, args["id"])
        p["status"] = "SENDING"
        s.update(result="SENDING", product_tag=_marker(args["id"], {}))
        s["task"] = dict(state="SENDING", id=p["id"], priority=p["priority"])
    elif code == "PAY_STOP":
        _pause(s, events, True)
        s["result"] = "STOPPED"
    elif code == "PAY_DELETE":
        s["products"].remove(_product(s, args["id"]))
        s.update(result="DELETED", product_tag=_marker(args["id"], {}))
    elif code == "FDIR_ACK":
        s["alarms"][args["alarm"]]["ack"] = True
    _regulate(s)
    s["command_count"] += 1
    s["command_tag"] = _marker(code, args)
    _event(s, events, "EJECUCION", code + " · " + COMANDOS[code]["label"])
    return events


def verificar(tm, code, args, quality=None, before=None):
    """Exige calidad en cada canal de evidencia. La autoridad valida la secuencia y el plazo."""
    validar(code, args)
    if quality:
        tm = {k: v for k, v in tm.items() if quality.get(k, "GOOD") == "GOOD"}
    try:
        return _effect(tm, code, args, before)
    except (KeyError, TypeError):
        # Evidencia ausente, inválida o de tipo incompatible. No acreditar la orden.
        return False


def _effect(tm, code, args, before):
    if tm["OBC_TC_TAG"] != _marker(code, args) or tm["OBC_TC_COUNT"] <= 0:
        return False
    if code == "SYS_QUERY":
        return tm["OBC_QUERIES"] > (before["OBC_QUERIES"] if before is not None else 0)
    if code == "SYS_MODE":
        return tm["OBC_MODE"] == args["mode"]
    if code == "EPS_CHANNEL":
        return tm["EPS_" + args["channel"] + "_ON"] == args["enabled"]
    if code == "TCS_ISOLATE":
        channel = "TCS_" + args["heater"]
        return (
            tm[channel + "_ISO"] and not tm[channel + "_ON"] and tm["EPS_W_" + args["heater"]] == 0
        )
    if code == "TCS_HEATER":
        channel = "TCS_" + args["heater"]
        request = tm[channel + "_CMD"]
        return (
            tm[channel + "_MODE"] == args["mode"]
            and (args["mode"] == "AUTO" or request == (args["mode"] == "ON"))
            and tm[channel + "_ON"] == request
        )
    if code == "TCS_SELECT":
        return tm["TCS_SENSOR"] == args["sensor"]
    if code == "ADCS_MODE":
        return tm["ADCS_MODE"] == args["mode"] and tm["ADCS_TRACK"]
    if code == "ADCS_WHEEL":
        return tm["ADCS_WHEEL"] == args["wheel"] and tm["ADCS_TRACK"]
    if code == "OBC_RESTART":
        return tm["OBC_PAY_PROC"]
    if code == "OBC_REBOOT":
        return tm["OBC_STATE"] == "RUN" and tm["OBC_BOOT"] == "RECOVERY"
    if code == "COMMS_SELECT":
        return (
            tm["COMMS_" + args["chain"]] == args["side"]
            and tm["COMMS_" + args["chain"] + "_" + args["side"]]
        )
    if code in ("PAY_ACQUIRE", "PAY_DOWNLINK", "PAY_DELETE") and tm["PAY_TAG"] != _marker(
        args["id"], {}
    ):
        return False
    if code == "PAY_ACQUIRE":
        return tm["PAY_RESULT"] in ("IMAGING", "STORED")
    if code == "PAY_DOWNLINK":
        return tm["PAY_RESULT"] in ("SENDING", "DELIVERED")
    if code == "PAY_STOP":
        return tm["PAY_STATE"] in ("IDLE", "OFF") and tm["PAY_RESULT"] == "STOPPED"
    if code == "PAY_DELETE":
        return tm["PAY_RESULT"] == "DELETED" and (
            tm["OBC_FREE"] == before["OBC_FREE"] + PRODUCT_MIB
            if before is not None
            else tm["OBC_FREE"] >= PRODUCT_MIB
        )
    if code == "FDIR_ACK":
        return bool(tm["FDIR_ACK_MASK"] & (1 << list(ALARMAS).index(args["alarm"])))
    return False
