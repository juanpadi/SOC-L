"""Arranque exclusivo de Operations en una copia privada autenticada en ambos extremos."""

import os
import time
from concurrent.futures import ThreadPoolExecutor

EXCLUIDOS = ("var/ossec", "var/lib/wazuh-indexer", "var/lib/filebeat")


def aislar(iso, work):
    iso.require(os.getpid() == 1 and os.geteuid() == 0)
    run = iso.run
    tar = ("tar", "-xzpf", "-", "--numeric-owner", "--acls", "--xattrs", "-C", work / "sistema")
    elapsed = None

    def selective(*args, **kwargs):
        nonlocal elapsed
        if args[0] != "tar":
            return run(*args, **kwargs)
        # El formato de la orden pertenece al restaurador. Ante cambios,
        # no se reemplazan a ciegas sus opciones de extracción o su destino.
        iso.require(args == tar and elapsed is None and set(kwargs) == {"stdin"})
        start = time.monotonic()
        result = run(
            "tar",
            "-xpf",
            "-",
            "-I",
            "/usr/bin/python3 -IB -m gzip",
            "-b",
            "256",
            "--anchored",
            "--no-wildcards",
            *("--exclude=" + name for name in EXCLUIDOS),
            *tar[3:],
            **kwargs,
        )
        elapsed = round(time.monotonic() - start, 3)
        return result

    iso.run = selective
    try:
        iso.isolate(work)
    finally:
        iso.run = run
    iso.require(elapsed is not None)
    iso.require(all(not os.path.lexists("/" + path) for path in EXCLUIDOS))
    iso.extraccion_s = elapsed


def iniciar(iso, apertura):
    """Sólo mientras se inicializan hijos y se espera la primera muestra de la API."""
    wait = iso.wait

    def rapido(test, child=None, seconds=70):
        start = time.monotonic()
        deadline = start + seconds
        gap = 0.04 if child is not None else 0.225
        while True:
            if child is not None:
                iso.require(child.poll() is None)
            try:
                result = test()
                if result:
                    return result
            except (RuntimeError, OSError, ValueError, iso.subprocess.CalledProcessError):
                pass
            iso.require(time.monotonic() < deadline)
            time.sleep(gap)
            if child is not None or time.monotonic() - start >= 4:
                gap = min(0.6, gap * 2)

    iso.wait = rapido
    try:
        apertura()
    finally:
        iso.wait = wait


def zabbix(iso, provisionar):
    """Aprovecha la sincronización inicial con PostgreSQL sin omitir la verificación."""
    start = iso.start
    provisionado = False

    def iniciar_proceso(*args, **kwargs):
        nonlocal provisionado
        if args[0] == "zabbix_server":
            # La API web funciona desde la puesta en marcha de PHP y nginx.
            # El restaurador ya contrastó las cuentas y las series de la copia.
            iso.require(iso.stage == "zabbix_servidor" and not provisionado)
            iso.require(args == ("zabbix_server", "-f", "-c", "/etc/zabbix/zabbix_server.conf"))
            provisionar()
            provisionado = True
            iso.stage = "zabbix_servidor"
        return start(*args, **kwargs)

    iso.start = iniciar_proceso
    try:
        iso.zabbix()
        iso.require(provisionado)
    finally:
        iso.start = start


def confirmar(ground, frontend, send):
    # El alta del lector y la sonda no comparten una sesión de Zabbix.
    # Ningún puente se abre hasta completar las dos comprobaciones.
    with ThreadPoolExecutor(max_workers=1) as pool:
        probe = pool.submit(ground.observe, 1, 0)
        lector = frontend(ground)
        send({"enlace": ground.inspect()["link"]})
        probe.result()
    ground.pro = lector
