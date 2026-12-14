"""Instalación offline de una entrega ya generada. El árbol de trabajo no aporta bibliotecas."""

import hashlib
import os
import re
import shutil
import subprocess
import sys
import time
from pathlib import Path
from tempfile import TemporaryDirectory
from zipfile import ZipFile

from scripts.distribuir import DEST, ROOT, audit, git, sources
from scripts.requisitos import checked_node, preflight
from socl.ubicacion import en_unidad_local


def wheels(target):
    target.mkdir()
    missing = {
        line.split(":")[-1]: line.split(" --")[0]
        for line in (ROOT / "requirements.txt").read_text("utf8").splitlines()
    }
    for file in (ROOT / ".local/pip").rglob("*"):
        if (
            file.suffix not in (".body", ".whl")
            or not file.is_file()
            or file.stat().st_size > 100 * 1024**2
        ):
            continue
        with file.open("rb") as stream:
            digest = hashlib.file_digest(stream, "sha256").hexdigest()
        if digest not in missing:
            continue
        with ZipFile(file) as wheel:
            record = next(n for n in wheel.namelist() if n.endswith(".dist-info/WHEEL"))
            tags = re.findall(r"^Tag: (\S+)", wheel.read(record).decode(), re.M)
            tag = next(t for t in tags if t.startswith(("cp3", "py3")))
            name = record.removesuffix(".dist-info/WHEEL") + "-" + tag + ".whl"
            if not re.fullmatch(r"[\w.-]+\.whl", name):
                raise ValueError("Nombre inválido de wheel.")
            shutil.copyfile(file, target / name)
            del missing[digest]
    if missing:
        raise RuntimeError(f"Falta caché offline para {list(missing.values())}")


def main():
    if not en_unidad_local(ROOT) or not sys.platform.startswith("win"):
        raise RuntimeError("Ensayo previsto para Windows en la unidad del proyecto.")
    if not preflight():
        raise RuntimeError("Revisá el entorno del auditor.")
    node_dir = str(Path(checked_node()).parent)
    python_dir = str(Path(sys.base_prefix))
    commit = git("rev-parse", "HEAD").decode().strip()
    name = "SOC-L-fuentes-" + commit[:12]
    package = DEST / name / (name + ".zip")
    checksum = audit(package, name + "/", sources(commit))
    if checksum != (package.parent / "SHA256SUMS").read_text("ascii").split()[0]:
        raise RuntimeError("SHA no coincide.")
    if ROOT.parent.resolve() != ROOT.parent:
        raise RuntimeError("Raíz redirigida.")
    with TemporaryDirectory(prefix="Ensayo SOC-L Ñandú ", dir=ROOT.parent) as temp:
        base = Path(temp)
        work = base / name
        with ZipFile(package) as z:
            if z.testzip() is not None or z.comment.decode() != commit:
                raise RuntimeError("ZIP inconsistente.")
            z.extractall(base)
        local = work / ".local"
        (local / "tmp").mkdir(parents=True)
        pool = base / "wheels"
        wheels(pool)
        shutil.copytree(ROOT / ".local/npm/_cacache", local / "npm/_cacache")
        env = {
            **os.environ,
            "PATH": os.pathsep.join((python_dir, node_dir, os.environ["PATH"])),
            "PYTHONPATH": str(work),
            "PIP_FIND_LINKS": pool.as_uri(),
            "PIP_NO_INDEX": "1",
            "npm_config_offline": "true",
            "SOCL_NO_PAUSA": "1",
            "PLAYWRIGHT_BROWSERS_PATH": str(ROOT / ".local/browsers"),
        }
        env.update({n: str(local / "tmp") for n in ("TMP", "TEMP", "TMPDIR")})

        # Perfil de archivos del ensayo. DPAPI sigue ligado a la cuenta real de Windows.
        profile = local / "perfil nuevo"
        for env_name, tail in [
            ("USERPROFILE", ""),
            ("HOME", ""),
            ("APPDATA", "Roaming"),
            ("LOCALAPPDATA", "Local"),
            ("XDG_CONFIG_HOME", "config"),
            ("XDG_CACHE_HOME", "cache"),
            ("ASTROPY_CACHE_DIR", "astrocache"),
            ("ASTROPY_CONFIG_DIR", "astroconfig"),
        ]:
            folder = profile / tail
            folder.mkdir(exist_ok=True, parents=True)
            env[env_name] = str(folder)

        def run(title, command, limit=300):
            start = time.monotonic()
            proc = subprocess.run(command, cwd=work, env=env, capture_output=True, timeout=limit)
            print(title, proc.returncode, round(time.monotonic() - start, 2), "s", flush=True)
            if proc.returncode:
                print((proc.stdout + proc.stderr).decode("utf8", "replace")[-1600:])
                raise SystemExit(proc.returncode)
            print((proc.stdout + proc.stderr).decode("utf8", "replace")[-370:], flush=True)

        print("Fuente", commit, checksum, flush=True)
        # El navegador del auditor vive en el proyecto original. El proceso
        # de estudio arranca sin site-packages ni dependencias instaladas.
        assert not (work / ".venv").exists() and not (work / "node_modules").exists()
        env["NODE_PATH"] = str(ROOT / "node_modules")
        run(
            "Academia antes de instalar",
            [sys.executable, "-B", "-S", "-m", "scripts.entrada9", "--estudio"],
        )
        del env["NODE_PATH"]
        run("Instalación", [os.environ["COMSPEC"], "/d", "/c", "Instalar.cmd", "interno"])
        python = [str(work / ".venv/Scripts/python.exe"), "-B"]
        run(
            "Rutas",
            [
                *python,
                "-c",
                "import flask,skyfield,socl,sys; from pathlib import Path as P; assert all(P(p).is_relative_to(P.cwd()) for p in (sys.prefix,flask.__file__,skyfield.__file__,socl.__file__))",
            ],
        )
        run("Inventario", [*python, "-m", "scripts.inventario8"])
        run("Pruebas", [os.environ["COMSPEC"], "/d", "/c", "Probar.cmd"])
        run("Primeros pasos", [*python, "-m", "scripts.entrada9"])
        run("Entrenamiento", [*python, "-m", "scripts.validar_hub"])
        shutil.copytree(
            ROOT / ".local/browsers", local / "browsers", ignore=shutil.ignore_patterns(".links")
        )
        for args in ([], ["--modular"]):
            run("Clásico " + str(args), [*python, "scripts/browser_test.py", *args])
    print("Árbol temporal retirado.", flush=True)


if __name__ == "__main__":
    main()
