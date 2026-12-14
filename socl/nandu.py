"""Modelo físico de ÑANDÚ-1, sin reloj propio, archivo ni credenciales."""

import math

CAPACITY_WH = 96
COMMANDS = {"SAFE", "ISOLATE", "NOMINAL"}
STATE = ("wh", "temp", "heater", "safe")


def power(s, light, contact):
    # Portadora sólo en visibilidad. SAFE desconecta carga útil.
    solar = 46.0 if light else 0.0
    demand = 11.0 + 8 * (not s["safe"]) + 5 * contact + 38 * s["heater"]
    return solar, demand


def integrate(s, dt, light, contact):
    solar, demand = power(s, light, contact)
    net = solar - demand
    stored = net * 0.92 if net >= 0 else net / 0.94
    s["wh"] = min(CAPACITY_WH, max(0, s["wh"] + stored * dt / 3600))
    # Nodo del módulo térmico, R efectiva en K/W, tau=120 s.
    equilibrium = (12 if light else -6) + demand * 0.93
    s["temp"] = equilibrium + (s["temp"] - equilibrium) * math.exp(-dt / 120)
    if s["wh"] <= 0.25 * CAPACITY_WH or s["temp"] >= 45:
        s["safe"] = True


def simulate(state, dt, light, contact, command, sample):
    """Paso determinista. El llamador decide si confirma o descarta el resultado."""
    s = state.copy()
    if dt:
        integrate(s, dt, light, contact)
    if command == "HEATER_FAULT":
        s.update(heater=True, safe=True)
    elif command == "ISOLATE":
        s["heater"] = False
    elif command in ("SAFE", "NOMINAL"):
        s["safe"] = command == "SAFE"
    elif command is not None:
        raise ValueError("Acción desconocida en el modelo.")
    return s, readings(s, sample) if sample is not None else None


def readings(s, sunlit):
    # Magnitudes que se recibirían con portadora activa. Enlace descarta fuera de vista.
    solar, demand = power(s, sunlit, True)
    soc = s["wh"] / CAPACITY_WH
    return dict(
        mode="SAFE" if s["safe"] else "NOMINAL",
        solar=solar,
        load=demand,
        battery=round(100 * soc, 4),
        voltage=round(12 + 4.8 * soc - 0.002 * demand, 4),
        temp=round(s["temp"], 3),
        heater=s["heater"],
        sunlit=sunlit,
    )
