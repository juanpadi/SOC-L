"""Coste observado de la separación en la unidad del proyecto. No establece umbrales de tiempo real."""

from contextlib import closing
from pathlib import Path
from statistics import median
from tempfile import TemporaryDirectory
from time import perf_counter

from socl.archive import Archive
from socl.mission import Mission
from socl.ubicacion import en_unidad_local

TMP = Path(__file__).resolve().parents[1] / ".local" / "tmp"


def trial(modular):
    with TemporaryDirectory(dir=TMP, prefix="medicion-") as folder:
        path = Path(folder)
        begin = perf_counter()
        with closing(Mission(Archive(path), modular=modular)) as mission:
            ready = perf_counter()
            rev = mission.action("turno", "operador", "STEP60", 0)
            contact = perf_counter()
            for _ in range(4):
                rev = mission.action("turno", "operador", "STEP60", rev)
            if mission.store.read()["link"] is not None:
                raise RuntimeError("Se esperaba pérdida de señal a T+360 s.")
            gap = perf_counter()
            mission.action("turno", "operador", "NEXT_PASS", rev)
            acquired = perf_counter()
            state = mission.store.read()
            if (state["t"], state["tm"]["seq"], state["link"]) != (5228, 177, "USH"):
                raise RuntimeError("Adquisición inesperada en la medición.")
            mission.store.verify()
        return (
            (ready - begin) * 1000,
            (contact - ready) * 1000,
            (acquired - gap) * 1000,
            (path / "mission.sqlite").stat().st_size,
        )


def main():
    if not en_unidad_local(TMP) or TMP.resolve() != TMP:
        raise SystemExit(
            "Se requiere una carpeta temporal del proyecto en la unidad del proyecto, sin enlaces."
        )
    TMP.mkdir(parents=True, exist_ok=True)
    results = {"clásico": [], "modular": []}
    for _ in range(3):
        for mode in results:
            results[mode].append(trial(mode == "modular"))
    print("Medianas locales de tres ensayos sin navegador ni cuentas")
    for mode, runs in results.items():
        start, step, jump, size = map(median, zip(*runs, strict=True))
        print(
            f"{mode} · inicio {start:.1f} ms · +60 s {step:.1f} ms · "
            f"próximo pase {jump:.1f} ms · SQLite {size} bytes"
        )


if __name__ == "__main__":
    main()
