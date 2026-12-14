"""ZIP de fuentes desde los blobs de un único commit. Sólo biblioteca estándar y Git."""

import ctypes
import hashlib
import os
import re
import stat
import subprocess
import sys
from dataclasses import dataclass
from io import BytesIO
from pathlib import Path, PurePosixPath
from tempfile import TemporaryDirectory
from zipfile import ZipFile

if __package__:
    from . import auditar_publicacion as review
else:
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    import auditar_publicacion as review

ROOT = Path(__file__).resolve().parents[1]
DEST = ROOT / ".local" / "distribuciones"
TOP = {
    "LICENSE",
    "Asistente.cmd",
    ".gitattributes",
    ".gitignore",
    ".prettierrc.json",
    "README.md",
    "README.es.md",
    "Comprobar.cmd",
    "Preparar.cmd",
    "SECURITY.md",
    "CODE_OF_CONDUCT.md",
    "CONTRIBUTING.md",
    "CHANGELOG.md",
    "THIRD_PARTY_NOTICES.md",
    "CITATION.cff",
    "DESIGN_SYSTEM.md",
    "package-lock.json",
    "package.json",
    "requirements.in",
    "requirements.txt",
    "ruff.toml",
    "Iniciar.cmd",
    "Probar.cmd",
    "Instalar.cmd",
    "ProbarAustral.cmd",
    "Austral.cmd",
    "Yamcs.cmd",
    "Centro.cmd",
    "SOC-L.cmd",
    "Distribuir.cmd",
}
FOLDERS = {"austral", "docs", "integraciones", "scripts", "socl", "tests"}
TEXT = {
    ".py",
    ".cmd",
    ".cjs",
    ".js",
    ".css",
    ".html",
    ".svg",
    ".license",
    ".md",
    ".java",
    ".policy",
    ".xml",
    ".yaml",
    ".sh",
}
FIXTURES = {
    "docs/publicacion/CC-BY-4.0.txt",
    "scripts/preparar.ps1",
    "docs/publicacion/sbom.cdx.json",
    ".github/ISSUE_TEMPLATE/error.yml",
    ".github/ISSUE_TEMPLATE/mejora.yml",
    ".github/PULL_REQUEST_TEMPLATE.md",
    ".github/workflows/verificar.yml",
    "austral/comparacion.png",
    "socl/ui/brand/austral.ico",
    "integraciones/identidad/login/theme.properties",
    "integraciones/wazuh/eventos-prueba.jsonl",
    "integraciones/wazuh/logtest.jsonl",
    "integraciones/zabbix/metricas-prueba.json",
    "integraciones/zabbix/plantilla.json",
    "docs/etapa3/instancia.json",
    "docs/etapa3/comparacion.json",
    "docs/etapa4/yamcs.json",
    "docs/etapa4/yamcs-politica.json",
    "docs/etapa4/yamcs-persistente.json",
    "docs/etapa4/wazuh.json",
    "docs/etapa4/zabbix.json",
    "docs/etapa4/recursos.json",
    "docs/etapa4/diagnostico.json",
}
FORBIDDEN = {
    "node_modules",
    "__pycache__",
    "env",
    "venv",
    "cache",
    "tmp",
    "logs",
    "dist",
    "build",
    "respaldos",
    "escenarios",
    "mission",
    "exportaciones",
    "telemetria",
    "observacion",
    "conectores",
    "secrets",
    "credentials",
}
PRIVATE = re.compile(
    rb"-----BEGIN (?:[A-Z0-9 ]* )?PRIVATE KEY-----|SQLite format 3\x00|"
    rb"(?:gh[pousr]_[0-9A-Za-z]{36,}|github_pat_[\w]{40,}|AKIA[A-Z0-9]{16})"
)


def allowed(name):
    path = PurePosixPath(name)
    if review.route(name):
        return False
    if name == "docs/etapa3/packet-viewer.png" or name.startswith("scripts/tutorial10/"):
        return False
    if name in TOP or name in FIXTURES:
        return True
    if path.parts[0] not in FOLDERS or any(
        p.startswith(".") or p.lower() in FORBIDDEN for p in path.parts
    ):
        return False
    if name in {"integraciones/directorio/paquetes.json", "docs/etapa8/componentes.cdx.json"}:
        return True
    if path.suffix == ".vtt":
        return bool(re.fullmatch(r"docs/etapa8/academia/subtitulos/(0[1-9]|10)-[a-z-]+\.vtt", name))
    if path.suffix in (".woff2", ".png"):
        return name.startswith(("docs/", "austral/capturas/", "austral/ui/", "socl/ui/"))
    if path.name in ("OFL-Mono.txt", "OFL-Sans.txt"):
        return True
    return path.suffix.lower() in TEXT


def git(*args, data=None):
    return subprocess.check_output(
        ["git", "--no-replace-objects", *args],
        cwd=ROOT,
        input=data,
        env={**os.environ, "TZ": "UTC"},
    )


@dataclass(frozen=True)
class Inventory:
    """La lista que se entrega a git archive también identifica la revisión y sus blobs."""

    commit: str
    names: tuple[str, ...]
    blobs: tuple[bytes, ...]

    def __iter__(self):
        return iter(self.names)

    def __len__(self):
        return len(self.names)


def sources(commit):
    if (
        not re.fullmatch(r"(?:[0-9a-f]{40}|[0-9a-f]{64})", commit)
        or git("cat-file", "-t", commit).strip() != b"commit"
    ):
        raise ValueError("Se requiere el identificador completo de un commit.")
    files = []
    blobs = []
    for row in git("ls-tree", "-rz", commit).split(b"\x00"):
        if not row:
            continue
        meta, path = row.split(b"\t", 1)
        name = path.decode("utf-8")
        if name in {"docs/ejecucion.txt", "docs/etapa3/packet-viewer.png"} or name.startswith(
            "scripts/tutorial10/"
        ):
            continue  # Datos privados y taller audiovisual separado.
        if not meta.startswith((b"100644 blob ", b"100755 blob ")) or not allowed(name):
            raise ValueError(f"Revisar antes de distribuir un archivo no admitido: {name}")
        files.append(name)
        blobs.append(meta.split(b" ")[2])
    if not TOP.issubset(files):
        raise ValueError("Faltan archivos del proyecto en el commit.")
    return Inventory(commit, tuple(files), tuple(blobs))


def _contents(files):
    # Lectura por identificador, sin consultar HEAD de nuevo, el índice local ni
    # los filtros del árbol de trabajo. La salida de --batch conserva el orden.
    stream = BytesIO(git("cat-file", "--batch", data=b"\n".join(files.blobs) + b"\n"))
    for name, oid in zip(files.names, files.blobs, strict=True):
        header = stream.readline().split()
        if len(header) != 3 or header[:2] != [oid, b"blob"] or not header[2].isdigit():
            raise ValueError(f"No se pudo comprobar el blob de {name}.")
        size = int(header[2])
        body = stream.read(size)
        if len(body) != size or stream.read(1) != b"\n":
            raise ValueError(f"Lectura incompleta del blob de {name}.")
        # Única transformación de contenido prevista en .gitattributes.
        # Se proyecta el blob a CRLF y se compara el ZIP sin normalizarlo.
        if name.endswith(".cmd"):
            body = re.sub(rb"(?<!\r)\n", b"\r\n", body)
        yield name, body
    if stream.read(1):
        raise ValueError("Sobran datos en la lectura de objetos de Git.")


def audit(path, prefix, files):
    if not isinstance(files, Inventory):
        raise ValueError("Se requiere el inventario obtenido del commit con sources().")
    if prefix != f"SOC-L-fuentes-{files.commit[:12]}/":
        raise ValueError("Prefijo ajeno a la revisión.")
    expected = {prefix + f for f in files}
    if len({f.casefold() for f in expected}) != len(files):
        raise ValueError("Hay rutas indistinguibles en Windows.")
    dirs = {str(p) + "/" for f in expected for p in PurePosixPath(f).parents if p.parts}
    with path.open("rb") as stream, ZipFile(stream) as package:
        stream.seek(0)
        if stream.read(4) != b"PK\x03\x04":
            raise ValueError("Cabecera ajena al paquete.")
        # El último registro ZIP debe terminar justo al final del archivo con el SHA Git.
        stream.seek(-22 - len(files.commit), os.SEEK_END)
        end = stream.read()
        if (
            end[:4] != b"PK\x05\x06"
            or int.from_bytes(end[20:22], "little") != len(files.commit)
            or end[22:] != files.commit.encode("ascii")
            or package.comment != end[22:]
        ):
            raise ValueError("El ZIP pertenece a otra revisión o contiene un anexo.")
        items = package.infolist()
        if (
            len({item.filename for item in items}) != len(items)
            or {item.filename for item in items if not item.is_dir()} != expected
        ):
            raise ValueError("El ZIP no reproduce exactamente el inventario permitido.")
        for item in items:
            kind = stat.S_IFMT(item.external_attr >> 16)
            if (
                item.comment
                or item.flag_bits & 1
                or item.orig_filename != item.filename
                or kind
                not in (
                    0,
                    stat.S_IFDIR if item.is_dir() else stat.S_IFREG,
                )
            ):
                raise ValueError(f"Tipo de entrada no permitido: {item.filename}")
            if item.is_dir() and (
                item.filename not in dirs or item.file_size or package.read(item)
            ):
                raise ValueError(f"Directorio inesperado: {item.filename}")
        for name, body in _contents(files):
            item = package.getinfo(prefix + name)
            if item.file_size != len(body) or package.read(item) != body:
                raise ValueError(f"El contenido difiere del commit: {item.filename}")
            if (
                not allowed(name)
                or PRIVATE.search(body)
                or any(review.findings(name, name))
                or any(review.payload(name, body))
            ):
                raise ValueError(f"Archivo no distribuible: {item.filename}")
        stream.seek(0)
        return hashlib.file_digest(stream, "sha256").hexdigest()


def main():
    if (
        os.name != "nt"
        or len(ROOT.drive) != 2
        or ctypes.windll.kernel32.GetDriveTypeW(ROOT.anchor) != 3
        or DEST.resolve() != DEST
    ):
        raise ValueError(
            "La salida requiere una carpeta del proyecto en la unidad del proyecto sin enlaces."
        )
    commit = git("rev-parse", "--verify", "HEAD^{commit}").decode().strip()
    files = sources(commit)
    DEST.mkdir(parents=True, exist_ok=True)
    name = "SOC-L-fuentes-" + commit[:12]
    prefix = name + "/"
    final = DEST / name
    with TemporaryDirectory(dir=DEST, prefix=".zip-") as tmp:
        stage = Path(tmp) / "fuentes"
        stage.mkdir()
        output = stage / (name + ".zip")
        git(
            "archive",
            "--format=zip",
            f"--prefix={prefix}",
            f"--output={output}",
            commit,
            "--",
            *files,
        )
        checksum = audit(output, prefix, files)
        (stage / "SHA256SUMS").write_text(
            f"{checksum}  {output.name}\n", encoding="ascii", newline="\n"
        )
        if final.exists():
            for item in stage.iterdir():
                existing = final / item.name
                if existing.resolve() != existing or existing.read_bytes() != item.read_bytes():
                    raise FileExistsError(
                        "La salida existente es distinta. Se conservó sin cambios."
                    )
        else:
            stage.rename(final)
    print("Commit", commit)
    print(f"{len(files)} archivos verificados · SHA-256 {checksum}")
    print(final / output.name)


if __name__ == "__main__":
    try:
        main()
    except (ValueError, OSError, subprocess.SubprocessError) as exc:
        sys.exit(f"Distribución detenida. {exc}")
