"""Dinámica reproducible y reglas de vuelo de la única misión sintética."""

from functools import lru_cache
from math import ceil

import numpy as np
from skyfield.api import wgs84

from socl.flight import DAY, EPOCH, STATIONS, Flight

from . import nave
from .archivo import Invalid, check

CODES = tuple(row[0] for row in STATIONS)
ZERO = int(EPOCH.timestamp() * 1000)
HORIZON = 43200
PENDING = ("SOLICITADO", "APROBADO", "EN COLA")
PAY = {
    "PAY_ACQUIRE": nave.ACQUISITION_S,
    "PAY_DOWNLINK": 5 * ceil(nave.PRODUCT_MIB / nave.DOWNLOAD_MIB_S / 5),
}
RESERVE = nave.RESERVE_PCT


def integer(value, low, high):
    return type(value) is int and low <= value <= high


def validate(code, args):
    try:
        nave.validar(code, args)
    except ValueError as exc:
        raise Invalid(str(exc)) from exc


class Geometry:
    def __init__(self):
        self.flight = Flight()
        self.grid = lru_cache(maxsize=6)(self._grid)
        self.days = lru_cache(maxsize=3)(self._days)
        self.track = lru_cache(maxsize=4)(self.flight.track)

    def _grid(self, start):
        f = self.flight
        times = np.arange(start, start + 1800, 5)
        pos = f._position(times)
        lat, lon = wgs84.latlon_of(pos)
        angles = []
        for name in CODES:
            el, az, _ = (pos - f._sites[name].at(pos.t)).altaz()
            angles.append((el.degrees.tolist(), az.degrees.tolist()))
        return lat.degrees.tolist(), lon.degrees.tolist(), pos.is_sunlit(f._eph).tolist(), angles

    def at(self, t, s):
        start = t // 1800 * 1800
        lat, lon, sun, angles = self.grid(start)
        i = (t - start) // 5
        sites = []
        for k, (code, name, x, y, _) in enumerate(STATIONS):
            el, az = angles[k]
            status = s["stations"][code]
            available = not status["maintenance"] and not status["failed"]
            sites.append(
                dict(
                    id=code,
                    name=name,
                    lat=x,
                    lon=y,
                    el=el[i],
                    az=az[i],
                    visible=el[i] >= 10,
                    available=available,
                    **status,
                )
            )
        candidates = [
            p
            for p in sites
            if p["visible"] and p["available"] and s["selection"] in ("AUTO", p["id"])
        ]
        best = max(candidates, key=lambda p: p["el"], default=None)
        return dict(
            t=t,
            lat=lat[i],
            lon=lon[i],
            sunlit=sun[i],
            station=best["id"] if best else None,
            link=best is not None,
            el=best["el"] if best else -90.0,
            sites=sites,
        )

    def _days(self, day):
        f = self.flight
        f.passes(day * DAY)
        windows = list(f._schedule[1])
        start = day * DAY - 3600
        end = (day + 2) * DAY
        times = list(range(start, end, 30))
        sun = f.sunlight(times)
        shadow = []
        for i in range(1, len(times)):
            if sun[i] == sun[i - 1]:
                continue
            a, b = times[i - 1], times[i]
            while b - a > 1:
                middle = (a + b) // 2
                if f.sunlight([middle])[0] == sun[i]:
                    b = middle
                else:
                    a = middle
            if not sun[i]:
                shadow.append(dict(start=b, end=end))
            elif shadow:
                shadow[-1]["end"] = b
        return windows, shadow

    def calendar(self, t):
        windows, shadow = self.days(t // DAY)
        contacts = []
        for p in windows:
            if t < p["los"] and p["aos"] <= t + HORIZON:
                overlaps = [
                    dict(
                        with_site=w["station"],
                        start=max(w["aos"], p["aos"]),
                        end=min(w["los"], p["los"]),
                    )
                    for w in windows
                    if w is not p and w["aos"] < p["los"] and p["aos"] < w["los"]
                ]
                contacts.append(dict(**p, duration=p["los"] - p["aos"], overlaps=overlaps))
        return contacts, [
            dict(**e, duration=e["end"] - e["start"])
            for e in shadow
            if e["end"] > t and e["start"] <= t + HORIZON
        ]

    def close(self):
        self.flight.close()
        self.grid.cache_clear()
        self.days.cache_clear()
        self.track.cache_clear()


def _workload(s, plans):
    """Tramos de potencia incremental y reservas de memoria pendientes, sin leer el estado de vuelo."""
    v = s["last"]["values"]
    at = s["last"]["t"]
    image = nave.OBC_IMAGE_W + nave.CAMERA_IMAGE_W
    transfer = nave.OBC_FILE_W + nave.COMMS_FILE_W
    if v["PAY_STATE"] == "IMAGING":
        yield at, at + v["PAY_REMAIN_S"], image, nave.PRODUCT_MIB
    elif v["PAY_STATE"] == "SENDING":
        seconds = ceil((nave.PRODUCT_MIB - v["PAY_SENT"]) / nave.DOWNLOAD_MIB_S)
        yield at, at + seconds, transfer, 0
    for c in plans:
        if c["status"] not in PENDING and not (c["status"] == "EJECUTADO" and c["at"] >= at):
            continue
        start = c["at"]
        if c["code"] == "PAY_ACQUIRE":
            yield start, start + nave.ACQUISITION_S, image, nave.PRODUCT_MIB
        elif c["code"] == "PAY_DOWNLINK":
            sent = next((p["sent"] for p in s["products"] if p["id"] == c["args"]["id"]), 0)
            seconds = ceil((nave.PRODUCT_MIB - sent) / nave.DOWNLOAD_MIB_S)
            yield start, start + seconds, transfer, 0


def _edge(instant):
    # El paso (t-5, t] de la nave usa la geometría de t, incluso al cruzar el terminador.
    return ((instant - 1) // 5) * 5


def projection(s, shadow, plans, contacts=None, *, geo=None):
    """Balance por tramos desde la última TM recibida, sin anticipar fallas ni respuestas FDIR."""
    v = s["last"]["values"]
    now = s["t"]
    end = now + HORIZON
    origin = s["last"]["t"]
    age = now - origin
    if contacts is None:
        contacts = geo.calendar(now)[0] if geo else []
    if 0 < age <= HORIZON and geo:
        past_contacts, past_shadow = geo.calendar(origin)
        contacts = [*past_contacts, *contacts]
        shadow = [*past_shadow, *shadow]
    elif age:
        # Con más de un horizonte sin telemetría no se habilitan nuevas adquisiciones.
        origin = now
    dark = {(_edge(e["start"]), _edge(e["end"])) for e in shadow}
    links = {
        (_edge(p["aos"]), _edge(p["los"]))
        for p in contacts
        if s["selection"] in ("AUTO", p["station"])
        and not s["stations"][p["station"]]["failed"]
        and not s["stations"][p["station"]]["maintenance"]
    }
    tasks = list(_workload(s, plans))
    points = {origin, now, end}
    for start, stop, *_ in (*dark, *links, *tasks):
        points.update(x for x in (start, stop) if origin < x < end)
    # Una sola base continua. Descontar los transitorios que ya trae el corte.
    base = v["EPS_LOAD"] - v["EPS_W_AUX"] - v["EPS_W_COMMS"] + nave.COMMS_IDLE_W
    if v["PAY_STATE"] == "IMAGING":
        base -= nave.OBC_IMAGE_W + nave.CAMERA_IMAGE_W
    elif v["PAY_STATE"] == "SENDING":
        base -= nave.OBC_FILE_W
    sun = s["lit_watts"]
    capacity = v["EPS_CAPACITY"]
    energy = v["EPS_WH"]
    free = v["OBC_FREE"]
    curve = []
    previous = origin
    margin = 0
    for t in sorted(points):
        delta = max(-energy, min(capacity - energy, nave.energy_delta(-margin, t - previous)))
        capacity = max(
            nave.CAPACITY_WH / 2,
            capacity - abs(delta) * nave.CAPACITY_WH * nave.SOH_LOSS_PCT_PER_WH / 100,
        )
        energy = min(capacity, energy + delta)
        lit = not any(a <= t < b for a, b in dark)
        contact = any(a <= t < b for a, b in links)
        transient = sum(watts for a, b, watts, _ in tasks if a <= t < b)
        load = base + nave.COMMS_LINK_W * contact + transient
        margin = (sun if lit else 0) - load - nave.auxiliary_watts(v["EPS_AUX_ON"], lit)
        free -= sum(mib for a, _, _, mib in tasks if max(origin, a) == t)
        if t == now:
            night = load + nave.auxiliary_watts(v["EPS_AUX_ON"], False)
            available = max(0, energy - capacity * RESERVE / 100)
            minutes = 60 * available * nave.DISCHARGE_EFF / max(0.01, night)
        if t >= now:
            curve.append(
                dict(t=t, soc=round(100 * energy / capacity, 2), free=free, net=round(margin, 2))
            )
        previous = t
    return dict(
        curve=curve,
        reserve=RESERVE,
        free=free,
        min_soc=min(i["soc"] for i in curve),
        sun_w=sun,
        load_w=v["EPS_LOAD"],
        dark_minutes=round(minutes, 1),
        age=age,
    )


def check_plan(geo, s, drafts):
    """Las restricciones duras impiden el alta. Vuelven a comprobarse al liberar."""
    t = s["t"]
    windows, shadows = geo.calendar(t)
    other = [
        c for c in s["commands"] if c["status"] in PENDING and c not in drafts and c["at"] >= t
    ]
    active = [
        c
        for c in s["commands"]
        if c["status"] in ("VERIFICADO", "EJECUTADO")
        and c["code"] in PAY
        and c["at"] <= t < c["end"]
        and (
            c["status"] == "EJECUTADO" or s["last"]["values"]["PAY_STATE"] in ("IMAGING", "SENDING")
        )
    ]
    plans = other + active + drafts
    for c in drafts:
        code = c["code"]
        args = c["args"]
        at = c["at"]
        end = c["end"]
        site = c["station"]
        check(
            integer(at, t, t + HORIZON - 5) and at % 5 == 0 and end <= t + HORIZON,
            "Hora fuera del horizonte de 12 h o de la grilla de 5 s.",
        )
        check(site in ("AUTO", *CODES), "Estación desconocida.")
        if code != "PAY_ACQUIRE" or at == t:
            choices = [
                w
                for w in windows
                if w["aos"] <= at and end <= w["los"] and site in ("AUTO", w["station"])
            ]
            choices = [
                w
                for w in choices
                if not any(s["stations"][w["station"]][flag] for flag in ("failed", "maintenance"))
            ]
            check(choices, "Falta una ventana completa con estación disponible.")
            if site == "AUTO":
                c["station"] = max(choices, key=lambda w: w["max_el"])["station"]
        if code == "PAY_ACQUIRE":
            check(
                not any(e["start"] <= end and e["end"] > at for e in shadows),
                "La adquisición requiere iluminación durante toda la integración.",
            )
            check(
                not any(p["id"] == args["id"] for p in s["products"])
                and not any(
                    p is not c and p["code"] == code and p["args"]["id"] == args["id"]
                    for p in plans
                ),
                "Identificador de producto ya reservado.",
            )
            check(
                s["last"]["values"]["EPS_PAY_ON"],
                "La última trama indica la carga útil sin alimentación.",
            )
        if code == "PAY_DOWNLINK":
            stored = any(
                p["id"] == args["id"] and p["status"] in ("STORED", "PARTIAL")
                for p in s["products"]
            )
            planned = any(
                p["code"] == "PAY_ACQUIRE" and p["args"]["id"] == args["id"] and p["end"] <= at
                for p in plans
            )
            check(stored or planned, "Falta el producto o una adquisición anterior viable.")
            check(
                not any(
                    p is not c and p["code"] == code and p["args"]["id"] == args["id"]
                    for p in plans
                ),
                "Ya hay una descarga reservada para el producto.",
            )
        for p in plans:
            if (
                p is not c
                and at < p["end"]
                and p["at"] < end
                and not (code == "PAY_STOP" and p in active and p["status"] == "VERIFICADO")
            ):
                raise Invalid("Conflicto con la reserva " + p["id"] + ".")
    budget = projection(s, shadows, plans, windows, geo=geo)
    if any(c["code"] == "PAY_ACQUIRE" for c in drafts):
        check(budget["age"] <= HORIZON, "Se requiere nueva telemetría para proyectar recursos.")
        check(budget["free"] >= 0, "Capacidad insuficiente para el plan.")
        until = max(c["end"] for c in drafts)
        check(
            min(p["soc"] for p in budget["curve"] if p["t"] <= until) >= RESERVE,
            "Reserva energética insuficiente.",
        )
    return budget
