"""Preparación de un solo uso. La reserva no crea un libro ni concede acceso al Hub."""

import secrets
import time

from socl.avanzado.archivo import check, secure, wall

from . import sesion as ss

LIFETIME = 600


def request(ref):
    live = ss.info()
    check(
        live.get("state") == "preparado"
        and isinstance(ref, str)
        and ref
        and live["reservation"] == ref
        and not ss.stopped(live["sid"]),
        "Ya no está disponible esa preparación.",
    )
    path = ss.BASE / "comenzar.local"
    check(not requested(live["sid"], ref), "Inicio ya solicitado.")
    ss.save(path, dict(sid=live["sid"], reservation=ref, at=wall()))
    ss.log("comenzar", "solicitado", live["sid"])


def requested(sid, ref):
    try:
        msg = ss.read(ss.BASE / "comenzar.local")
    except FileNotFoundError:
        return False
    return (
        msg.get("sid") == sid
        and msg.get("reservation") == ref
        and -1000 <= wall() - msg["at"] < 15000
    )


def verify(ground, y, access, panel):
    # La autorización personal y el segundo factor se verifican al abrir el Hub.
    access.provider()._post("token/introspect", token="sin-sesion")
    archive = y.estado()
    check(
        archive["available"]
        and archive["run"] == y.run
        and archive["packets"] == archive["tc_pending"] == 0,
        "El archivo reservado no está vacío o perdió el enlace.",
    )
    g = ground.estado()
    check(
        g["servicio"] and g["interfaces"].get("zabbix") and g["zabbix"]["valid"],
        "La estación perdió el servicio o la sonda de Zabbix.",
    )
    check(
        not panel or (g["interfaces"].get("wazuh") and g["wazuh"]["agente"]),
        "El panel o el agente de Wazuh no respondió.",
    )


def wait(sid, stop, update, verify_services, started):
    ref = secrets.token_hex(16)
    path = secure(ss.BASE / "comenzar.local")
    path.unlink(missing_ok=True)
    verify_services()
    ready = time.monotonic()
    deadline = ready + LIFETIME
    next_tick = ready + 1
    next_probe = ready + 6
    ss.log("preparar", "ok", sid)
    update(
        state="preparado",
        phase="Infraestructura preparada · a la espera de inicio",
        reservation=ref,
        infrastructure=round(ready - started, 2),
        remaining=LIFETIME,
    )
    try:
        while not stop.wait(0.2):
            now = time.monotonic()
            if now >= deadline:
                break
            if requested(sid, ref):
                update(
                    state="inicio", reservation=None, remaining=None, phase="Revalidando servicios"
                )
                verify_services()
                if not stop.is_set() and not ss.stopped(sid) and time.monotonic() < deadline:
                    return now
                break
            if now >= next_probe:
                verify_services()
                next_probe = time.monotonic() + 6
            if now >= next_tick:
                next_tick = now + 1
                update(remaining=int(deadline - now) + 1)
        return None
    finally:
        path.unlink(missing_ok=True)
