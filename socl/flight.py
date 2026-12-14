"""Geometría orbital y de enlace para el escenario ficticio ÑANDÚ-1."""

from datetime import UTC, datetime
from importlib.resources import files
from math import pi, radians
from weakref import finalize

import numpy as np
from sgp4.api import WGS72, Satrec
from skyfield.api import EarthSatellite, load, load_file, wgs84

from .enlace import MASK, select_site

EPOCH = datetime(2026, 12, 12, 15, tzinfo=UTC)
DAY = 86400
STATIONS = (
    # Lugares sintéticos (latitud, longitud y altura elipsoidal en metros).
    ("COR", "Córdoba", -31.4, -64.2, 400),
    ("USH", "Ushuaia", -54.8, -68.3, 30),
    ("CAN", "Canarias", 28.3, -16.5, 600),
)


class Flight:
    """Tiempos en segundos de misión, inclusive para consultas históricas."""

    def __init__(self):
        ts = load.timescale(builtin=True)
        self._epoch = ts.from_datetime(EPOCH)
        # load_file sólo abre un archivo local y falla si falta la efeméride.
        kernel = files("skyfield_data") / "data" / "de421.bsp"
        self._eph = load_file(str(kernel))
        self.close = finalize(self, self._eph.close)

        days = (EPOCH - datetime(1949, 12, 31, tzinfo=UTC)).total_seconds() / DAY
        model = Satrec()
        model.sgp4init(
            WGS72,
            "i",
            0,
            days,  # Número interno ficticio
            0.0,
            0.0,
            0.0,  # B*, ṅ, n̈
            0.0005,
            0.0,  # Excentricidad y argumento del perigeo
            radians(97.6),
            radians(321),  # Inclinación y anomalía media
            15.05 * 2 * pi / 1440,
            radians(236),  # rad/min y nodo ascendente
        )
        self._sat = EarthSatellite.from_satrec(model, ts)
        self._sites = {
            code: wgs84.latlon(lat, lon, height) for code, _, lat, lon, height in STATIONS
        }
        self._schedule = (None, ())

    def _position(self, seconds):
        pos = self._sat.at(self._epoch + seconds / DAY)
        if np.any(pos.message):
            raise ValueError(f"Error de propagación SGP4: {pos.message}")
        return pos

    def at(self, t: int) -> dict:
        pos = self._position(t)
        point = wgs84.geographic_position_of(pos)
        stations = []
        for code, name, lat, lon, _ in STATIONS:
            el, az, dist = (pos - self._sites[code].at(pos.t)).altaz()
            stations.append(
                {
                    "id": code,
                    "name": name,
                    "lat": lat,
                    "lon": lon,
                    "el": float(el.degrees),
                    "az": float(az.degrees),
                    "range_km": float(dist.km),
                    "visible": bool(el.degrees >= MASK),
                }
            )
        best = select_site(stations)
        return {
            "lat": float(point.latitude.degrees),
            "lon": float(point.longitude.degrees),
            "alt_km": float(point.elevation.km),
            "speed_kms": float(np.linalg.norm(pos.velocity.km_per_s)),
            "sunlit": bool(pos.is_sunlit(self._eph)),
            "stations": stations,
            "link": best["id"] if best else None,
        }

    def sunlight(self, times: list[int]) -> list[bool]:
        # Acotar la memoria temporal de los cálculos de nutación de Skyfield.
        light = []
        for i in range(0, len(times), 2048):
            pos = self._position(np.asarray(times[i : i + 2048]))
            light.extend(pos.is_sunlit(self._eph).tolist())
        return light

    def track(self, t: int) -> list[list[float]]:
        pos = self._position(t + np.arange(-3000, 3001, 30))
        lat, lon = wgs84.latlon_of(pos)
        return np.column_stack((lon.degrees, lat.degrees)).tolist()

    def _windows(self, code, start, end):
        site = self._sites[code]
        moments, events = self._sat.find_events(site, start, end, altitude_degrees=MASK)
        if not len(events):
            return
        # find_events localiza cruces con resolución subsegundo. Evaluamos la
        # vecindad en la grilla entera que usa at() para resolver ambos bordes.
        centers = np.rint((moments - self._epoch) * DAY).astype(int)
        seconds = centers[:, None] + np.arange(-2, 3)
        times = self._epoch + seconds.ravel() / DAY
        el = (self._sat - site).at(times).altaz()[0].degrees.reshape(seconds.shape)
        window = None
        for event, samples, elevations in zip(events, seconds, el, strict=True):
            visible = samples[elevations >= MASK]
            if event == 0:
                window = {"station": code, "aos": int(visible[0])} if visible.size else None
            elif event == 1 and window is not None:
                peak = int(elevations.argmax())
                if elevations[peak] > window.get("max_el", -90):
                    window.update(peak=int(samples[peak]), max_el=float(elevations[peak]))
            elif event == 2 and window is not None:
                if visible.size and window.get("max_el", -90) >= MASK:
                    window["los"] = int(visible[-1]) + 1
                    yield window
                window = None

    def passes(self, t: int) -> list[dict]:
        """Pases activos y siguientes, con intervalos semiabiertos [aos, los)."""
        day = t // DAY
        cached_day, windows = self._schedule
        if cached_day != day:
            # Incluir pases en curso al comenzar el día y un día de anticipación.
            start = self._epoch + day - 1800 / DAY
            end = self._epoch + day + 2
            windows = sorted(
                (w for code in self._sites for w in self._windows(code, start, end)),
                key=lambda w: w["aos"],
            )
            self._schedule = (day, windows)
        return [dict(w) for w in windows if t < w["los"]][:8]
