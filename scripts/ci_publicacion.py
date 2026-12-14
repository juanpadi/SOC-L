"""Validación del checkout público. Sólo el subcomando vulnerabilidades usa red."""

import argparse
import json
import os
import re
import subprocess
import sys
import urllib.request
from pathlib import Path, PurePosixPath
from urllib.parse import unquote, urlsplit

ROOT = Path(__file__).resolve().parents[1]
MANUALS = (
    "LICENSE",
    "docs/publicacion/CC-BY-4.0.txt",
    "README.md",
    "README.es.md",
    "CONTRIBUTING.md",
    "SECURITY.md",
    "CODE_OF_CONDUCT.md",
    "THIRD_PARTY_NOTICES.md",
    "CHANGELOG.md",
    "CITATION.cff",
    "docs/publicacion/instalacion.md",
)


def ensure(ok, message):
    if not ok:
        raise ValueError(message)


def paths():
    raw = subprocess.check_output(["git", "ls-files", "-z"], cwd=ROOT)
    return [name.decode("utf8") for name in raw.split(b"\0") if name]


def syntax():
    if __package__:
        from .requisitos import checked_node
    else:
        sys.path.insert(0, str(ROOT / "scripts"))
        from requisitos import checked_node

    node = checked_node()
    for name in paths():
        target = ROOT / name
        if target.suffix == ".py":
            compile(target.read_bytes(), name, "exec")
        elif target.suffix in {".cjs", ".js"}:
            subprocess.run([node, "--check", target], cwd=ROOT, check=True)
        elif target.suffix == ".json":
            json.loads(target.read_text("utf-8-sig"))
    print("Sintaxis Python, JavaScript y JSON comprobada.")


def links(src, text, files):
    errors = []
    for number, line in enumerate(
        re.sub(
            r"(?ms)^\x60\x60\x60.*?^\x60\x60\x60", lambda m: "\n" * m[0].count("\n"), text
        ).splitlines(),
        1,
    ):
        for item in re.findall(r"\[[^\]]*\]\(([^)\s]+)\)", line):
            url = urlsplit(item)
            if url.scheme in ("https", "http", "mailto") or not url.path:
                continue
            path = unquote(url.path)
            target = (ROOT / PurePosixPath(src).parent / path).resolve()
            if url.scheme or url.netloc or not target.is_relative_to(ROOT):
                errors.append(number)
                continue
            rel = target.relative_to(ROOT).as_posix()
            if rel not in files and rel != "." and not any(f.startswith(rel + "/") for f in files):
                errors.append(number)
    return errors


def documents():
    files = set(paths())
    for name in sorted(
        set(MANUALS) | {p for p in files if p.startswith("docs/publicacion/") and p.endswith(".md")}
    ):
        ensure(name in files, "Falta " + name)
        text = (ROOT / name).read_text("utf-8-sig")
        ensure(len(text.strip()) >= 32, "Documento incompleto: " + name)
        missing = links(name, text, files)
        ensure(not missing, f"Enlaces locales inválidos en {name}, líneas {missing}.")
    print("Documentación pública y enlaces locales comprobados.")


def distribution():
    from scripts.distribuir import DEST, audit, git, sources

    rev = git("rev-parse", "--verify", "HEAD^{commit}").decode().strip()
    name = "SOC-L-fuentes-" + rev[:12]
    folder = DEST / name
    expected = (folder / "SHA256SUMS").read_text("ascii").split()
    inventory = sources(rev)
    required = {
        "SOC-L.cmd",
        "Instalar.cmd",
        "Comprobar.cmd",
        "Preparar.cmd",
        "scripts/preparar.ps1",
        "scripts/motores.cmd",
        "scripts/Aprovisionar.cmd",
        "scripts/aprovisionar.py",
        "Asistente.cmd",
        "scripts/asistente.py",
        "scripts/plataforma_aula.py",
        "scripts/centro_aula.py",
        "integraciones/yamcs/instancia/ensayar.py",
        "integraciones/tierra/entorno.py",
        "scripts/identidad_aula.py",
        "docs/publicacion/licencia-propuesta.md",
        "docs/publicacion/derechos-medios.md",
        "docs/publicacion/aprovisionamiento.md",
        "scripts/requisitos.py",
        "scripts/instalador.py",
        *MANUALS,
    }
    ensure(required.issubset(inventory), "El paquete no incluye la documentación o el asistente.")
    digest = audit(folder / (name + ".zip"), name + "/", inventory)
    ensure(expected == [digest, name + ".zip"], "La huella de la distribución difiere.")
    print(len(inventory), "archivos contrastados con la revisión", rev, "SHA-256", digest)


def packages():
    queries = []

    def add(kind, key, version):
        ensure(re.fullmatch(r"(?:@[\w.-]+/)?[\w.-]{1,160}", key, re.ASCII), "Nombre inválido.")
        ensure(re.fullmatch(r"[0-9][A-Za-z0-9.+_-]{0,100}", version), "Versión no fijada.")
        queries.append({"package": {"ecosystem": kind, "name": key}, "version": version})

    for line in (ROOT / "requirements.txt").read_text("utf8").splitlines():
        match = re.fullmatch(r"([\w.-]+)==([\w.-]+) --hash=sha256:[0-9a-f]{64}", line)
        ensure(match, "Revisar versión y huella de Python.")
        add("PyPI", match[1], match[2])
    lock = json.loads((ROOT / "package-lock.json").read_text("utf8"))
    for folder, row in lock["packages"].items():
        if not folder:
            continue
        ensure(
            row["resolved"].startswith("https://registry.npmjs.org/")
            and row["integrity"].startswith("sha512-"),
            "Revisar origen npm.",
        )
        add("npm", folder.rsplit("node_modules/", 1)[-1], row["version"])
    ensure(0 < len(queries) <= 1000, "Tamaño del inventario no admitido.")
    return queries


def review(queries, results):
    ensure(len(results) == len(queries), "Respuesta OSV incompleta.")
    hits = 0
    for q, result in zip(queries, results, strict=True):
        ensure(
            isinstance(result, dict)
            and set(result) <= {"vulns", "next_page_token"}
            and not result.get("next_page_token"),
            "Respuesta OSV inesperada o paginada. Revisar a mano.",
        )
        for item in result.get("vulns", []):
            ensure(re.fullmatch(r"[A-Za-z0-9_.-]{1,120}", item["id"]), "Aviso sin identificar.")
            print(q["package"]["ecosystem"], q["package"]["name"], q["version"], item["id"])
            hits += 1
    ensure(hits == 0, "Hay avisos aplicables. Revisar cada componente antes de publicar.")


def vulnerabilities():
    ensure(
        os.environ.get("GITHUB_ACTIONS") == "true" and os.environ.get("SOC_L_PUBLIC") == "true",
        "La consulta externa sólo se activa en el flujo público.",
    )
    queries = packages()
    request = urllib.request.Request(
        "https://api.osv.dev/v1/querybatch",
        data=json.dumps({"queries": queries}).encode(),
        headers={"Content-Type": "application/json"},
    )
    with urllib.request.build_opener(urllib.request.ProxyHandler({})).open(
        request, timeout=45
    ) as result:
        ensure(result.geturl() == request.full_url, "Redirección en OSV.")
        review(queries, json.load(result)["results"])
    print(len(queries), "versiones contrastadas con OSV.")


if __name__ == "__main__":
    actions = {
        "sintaxis": syntax,
        "documentos": documents,
        "paquete": distribution,
        "vulnerabilidades": vulnerabilities,
    }
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("tarea", choices=actions)
    try:
        actions[parser.parse_args().tarea]()
    except (OSError, ValueError, KeyError, subprocess.CalledProcessError) as problem:
        sys.exit(str(problem))
