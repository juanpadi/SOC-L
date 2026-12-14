"""Recepción sintética por visibilidad geométrica. Sin transporte de radio."""

MASK = 10.0
ORBIT = ("lat", "lon", "alt_km", "speed_kms")
SITE = ("el", "az", "range_km")


def select_site(stations):
    best = max(stations, key=lambda site: site["el"])
    return best if best["el"] >= MASK else None


def geometry(geo, t, epoch, seq):
    if geo is None:
        return None
    return dict(
        seq=seq,
        t=t,
        utc=epoch + 1000 * t,
        orbit={k: geo[k] for k in ORBIT},
        stations=[{k: site[k] for k in ("id", *SITE)} for site in geo["stations"]],
    )


def receive(data, window):
    if window is None:
        return None
    site = select_site(window["stations"])
    if site is None:
        return None
    return dict(
        seq=window["seq"],
        utc=window["utc"],
        t=window["t"],
        station=site["id"],
        **data,
        **{k: round(window["orbit"][k], 5) for k in ORBIT},
        **{k: round(site[k], 4) for k in SITE},
    )
