"""Recorrido desde el proceso de escritorio hasta el Hub con un perfil sintético."""

import argparse
import os
import secrets
import subprocess
import threading
import time

from scripts.requisitos import checked_node


def counters():
    """CPU, máximo residente y bytes de E/S del proceso de bienvenida."""
    import ctypes as ct

    if os.name != "nt":
        return
    h = ct.c_void_p(-1)
    mem = (ct.c_size_t * 12)()
    io = (ct.c_ulonglong * 6)()
    mem[0] = ct.sizeof(mem)
    if ct.windll.psapi.GetProcessMemoryInfo(
        h, ct.byref(mem), mem[0]
    ) and ct.windll.kernel32.GetProcessIoCounters(h, ct.byref(io)):
        print(
            "Inicio · CPU s / pico MiB / E/S lectura y escritura MiB",
            round(time.process_time(), 3),
            *(round(x / 2**20, 2) for x in (mem[2], io[3], io[4])),
            flush=True,
        )


def main():
    parser = argparse.ArgumentParser()
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--tutorial", action="store_true")
    mode.add_argument("--estudio", action="store_true")
    mode.add_argument("--continuidad", action="store_true")
    parser.add_argument("--capturas", default="entrada")
    args = parser.parse_args()
    os.environ["SOCL_VALIDACION_ESSENTIAL"] = secrets.token_hex(8)
    started = time.perf_counter()
    from socl.campus.inicio import ROOT, Server

    dest = ROOT / ".local/etapa9" / args.capturas
    if not args.capturas.isascii() or not args.capturas.isalnum() or dest.resolve() != dest:
        raise ValueError
    dest.mkdir(parents=True, exist_ok=True)
    with Server() as server:
        thread = threading.Thread(target=server.listen, daemon=True)
        thread.start()
        print("Entrada local", round(time.perf_counter() - started, 3), "s", flush=True)
        try:
            subprocess.run(
                [
                    checked_node(),
                    "scripts/tutorial9.cjs" if args.tutorial else "scripts/entrada9.cjs",
                    str(dest),
                    "study" if args.estudio else "continuity" if args.continuidad else "all",
                ],
                text=True,
                input=server.url(),
                check=True,
                timeout=240,
                cwd=ROOT,
            )
            if args.estudio and server.desk.job is not None:
                raise RuntimeError("Se activó el laboratorio durante el estudio.")
        finally:
            server.desk.done = True
            thread.join(3)
            counters()
            job = server.desk.job
            if job and job.poll() is None:
                from socl.campus.sesion import cancel, info

                if info():
                    cancel()
                job.wait(timeout=60)


if __name__ == "__main__":
    main()
