"""Corte coordinado. Nunca publica un conjunto parcial ni opera sobre WSL por defecto."""

import json
import shutil
import sqlite3
import time
from contextlib import ExitStack, closing
from datetime import UTC, datetime

from integraciones import identidad
from integraciones.laboratorio import __main__ as centro
from integraciones.laboratorio import instalar, procesos
from integraciones.laboratorio.aceptacion import wait_ready
from integraciones.yamcs import servidor
from socl.__main__ import exclusive, location, verified
from socl.frontend import assets

from . import linux, paquete
from .custodia import ROOT, private

LOCAL = ROOT / ".local"
KC = identidad.KC.name
YAM = "etapa4/yamcs"


def _origin(path):
    if (
        not path.is_relative_to(LOCAL)
        or path.resolve() != path
        or path.is_symlink()
        or path.is_junction()
        or (path.is_file() and path.stat().st_nlink != 1)
    ):
        raise ValueError("Origen de copia enlazado o ajeno al laboratorio.")
    return path


def _copy(rel, dest, *, optional=False):
    src = _origin(LOCAL / rel)
    if optional and not src.exists():
        return
    if src.is_dir():
        for child in src.iterdir():
            _copy(child.relative_to(LOCAL), dest)
    elif src.is_file():
        target = dest / rel
        target.parent.mkdir(parents=True, exist_ok=True)
        with src.open("rb") as origin, target.open("xb") as out:
            shutil.copyfileobj(origin, out, 1024 * 1024)
    else:
        raise ValueError(f"Falta el componente {rel}.")


def _missions():
    directories = [location("mission")]
    directories.extend(
        location("escenarios", p.name) for p in location("escenarios").iterdir() if p.is_dir()
    )
    return [
        p for p in directories if (p / "mission.sqlite").exists() or (p / "integrity.key").exists()
    ]


def _snapshot(dest, hot):
    result = {}
    for directory in _missions():
        rel = directory.relative_to(LOCAL)
        db = _origin(directory / "mission.sqlite")
        _copy(rel / "integrity.key", dest)
        if hot:
            with (
                closing(sqlite3.connect(db.as_uri() + "?mode=ro", uri=True, timeout=4)) as src,
                closing(sqlite3.connect(dest / rel / "mission.sqlite")) as out,
            ):
                src.backup(out)
        else:
            _copy(rel / "mission.sqlite", dest)
        state = verified(dest / rel)
        if state["rate"] != 0:
            raise ValueError("Pausá todas las misiones antes de iniciar el corte.")
        result[rel.as_posix()] = {
            "tm": state["heads"]["tm"][0],
            "events": state["heads"]["events"][0],
            "t": state["t"],
        }
    if "escenarios/etapa4" not in result:
        raise ValueError("Escenario del centro ausente.")
    return result


def _windows(dest, hot):
    missions = _snapshot(dest, hot)
    for rel in (
        "etapa4/canal.key",
        "identidad/gestion.key",
        "identidad/socl.key",
        f"identidad/{KC}/conf",
        f"{YAM}/etc",
        f"{YAM}/instalado.json",
        f"{YAM}/acceso.json",
        f"{YAM}/oidc.key",
    ):
        _copy(rel, dest)
    for ext in ("uid", "pendiente"):
        for file in (LOCAL / "identidad").glob("usuario-*." + ext):
            _copy(file.relative_to(LOCAL), dest)
    _copy("etapa4/acceso-ensayo.json", dest, optional=True)
    if not hot:
        for rel in (
            f"identidad/{KC}/data/h2",
            f"{YAM}/data",
            f"{YAM}/entrada",
            f"{YAM}/classes",
            f"{YAM}/lib",
            "etapa4/entregas.json",
            "observacion",
            "conectores",
        ):
            _copy(rel, dest)
        for rel in (
            f"identidad/{KC}/themes",
            f"identidad/{KC}/data/transaction-logs",
            "etapa4/eventos-identidad.json",
        ):
            _copy(rel, dest, optional=True)
        for file in (LOCAL / "identidad").glob("keycloak.log*"):
            _copy(file.relative_to(LOCAL), dest)
    return missions


def _now():
    return datetime.now(UTC).isoformat(timespec="seconds")


def _preflight():
    private(paquete.BASE)
    if shutil.disk_usage(LOCAL).free < 12 * 1024**3:
        raise ValueError(
            "Se requieren al menos 12 GiB libres en la unidad del proyecto para este perfil."
        )
    if (
        not all(procesos.running(name) for name in ("socl", "puente", "identidad", "soporte"))
        or not identidad.ready()
        or not servidor.pid()
    ):
        raise ValueError("Iniciá el centro completo antes del corte coordinado.")
    # Descubrir un recurso incompleto mientras la consola aún está en servicio.
    assets()
    centro.linux.check_guest()
    servidor._check_install(servidor.BASE)
    wait_ready(15)


def _stop():
    # El proceso de soporte mantiene viva exclusivamente SOCL-Lab.
    procesos.stop("socl")
    procesos.stop("puente")
    for product in reversed(centro.GUESTS):
        centro.service(product, "detener")
    instalar.guest("systemctl", "stop", "socl-monitor")
    servidor.detener()
    procesos.stop("identidad")
    if any(procesos.running(i) for i in ("puente", "identidad", "socl")) or servidor._active(
        servidor.BASE
    ):
        raise RuntimeError("Cierre incompleto.")


def backup(name):
    dest = paquete.named("copias", name)
    before = paquete.named("previos", name)
    if dest.exists() or before.exists():
        raise FileExistsError("Nombre ya utilizado. Se conservan los conjuntos anteriores.")
    start = time.monotonic()
    _preflight()
    with exclusive(paquete.BASE / "bloqueo"), paquete.temp() as work:
        meta = {"utc": _now(), "base": "68e6b9c1db25", "keycloak": KC, "yamcs": "5.14.2"}
        with paquete.temp() as hot:
            snapshots = _windows(hot, True)
            paquete.create(hot, before, {**meta, "kind": "preventiva", "missions": snapshots})
        print("Copia preventiva verificada. Se inicia el cierre limpio.", flush=True)
        stage = private(work / "archivo")
        timer = time.monotonic()
        resume_error = None
        captured = False
        try:
            _stop()
            meta["cut_utc"] = _now()
            with ExitStack() as held:
                for p in _missions():
                    held.enter_context(exclusive(p))
                meta["missions"] = _windows(stage, False)
                meta["linux"] = linux.exportar(stage / "linux.tar.gz")
            captured = True
        finally:
            print("Reanudando el centro con los archivos originales.", flush=True)
            try:
                centro.start("todo")
            except (Exception, SystemExit) as exc:
                if not captured:
                    raise RuntimeError(
                        "Fallaron el corte y la reanudación. No hay una copia completa. "
                        "Ejecutá Centro.cmd iniciar y verificá el diagnóstico."
                    ) from exc
                resume_error = exc
            meta["pause_seconds"] = round(time.monotonic() - timer, 2)
        meta["kind"] = "fria"
        result = paquete.create(stage, dest, meta)
        result.update(
            seconds=round(time.monotonic() - start, 2),
            pause_seconds=meta["pause_seconds"],
            missions=meta["missions"],
            cut_utc=meta["cut_utc"],
        )
        print(json.dumps(result, ensure_ascii=False), flush=True)
        if resume_error:
            raise RuntimeError(
                "Copia fría publicada. Reanudación incompleta, ejecutá Centro.cmd iniciar y verificá el diagnóstico."
            ) from resume_error
        return result
