"""Control de publicación SOC-L. Sólo Git local, biblioteca estándar y salida estándar.

No ejecutar código del repositorio inspeccionado para auditar una copia ajena.
Usar una copia de confianza de este archivo y --raiz. Las referencias de diagnóstico
son SHA-256(ruta relativa POSIX UTF-8)[:12]. No se imprimen los valores detectados.
"""

import argparse
import base64
import hashlib
import json
import os
import re
import stat
import subprocess
import sys
from collections import Counter
from pathlib import Path, PurePosixPath
from urllib.parse import quote
from zlib import crc32

SBOM = "docs/publicacion/sbom.cdx.json"
LIMIT = 8 * 1024 * 1024
FORBIDDEN = set(
    """
.local .venv .env .aws .ssh .azure .kube .gnupg .git .vscode node_modules
__pycache__ .ruff_cache .pytest_cache venv tmp logs sessions secrets credenciales
credentials backups respaldos copias mision mission escenarios observacion cache caches sesiones
exportaciones playwright-report test-results browser-data perfil_privado
""".split()
)
TEXT = set(
    """
.py .ps1 .sh .cmd .js .cjs .mjs .java .md .txt .toml .ini .csv .json .yaml .yml
.html .css .svg .license .xml .policy .properties .cff .in .vtt .srt .rst
""".split()
)
SPECIAL = {
    "LICENSE",
    ".gitignore",
    ".gitattributes",
    ".editorconfig",
    ".prettierignore",
    "CODEOWNERS",
}
FIXTURES = {"integraciones/wazuh/logtest.jsonl", "integraciones/wazuh/eventos-prueba.jsonl"}
# Comparación por coincidencia exacta, no se excluyen pruebas ni directorios completos.
# Token sintético de introspección, marcadores de pruebas y nombre de un bundle de JS.
EXAMPLES = {
    "81299d7e310e1831": {
        "socl/campus/__main__.py",
        "socl/campus/reserva.py",
        "socl/centro/__main__.py",
    },
    "1b52c8bdf92c11de": {"tests/test_centro.py"},
    "8a476f2c21b46a30": {"tests/test_exportar.py"},
    "1872b5235ed465d9": {"tests/test_oidc.py"},
    "0a52bdf842bb4110": {"tests/test_puesto7.py"},
    "1d13ef4d61297529": {"tests/test_tierra8_acceso.py"},
    "2f97ef4d4c7d4bb2": {"tests/test_tierra8_acceso.py"},
    "c74649f0cd19cc1e": {"tests/test_identidad9.py"},
    "9142efd1e7ce680e": {"tests/test_identidad9.py"},
    "b732548d4900733d": {"tests/test_tierra6.py"},
    # Variable referenciada en el adaptador de identidad, sin su valor.
    "4f4e8774e46a9bef": {"integraciones/yamcs/avanzado/instancia.py"},
    # Numeración de secciones de NASA-STD-3001 que coincide con IPv4.
    "c323ac5e7c8cdaf5": {"austral/docs/referencias.md"},
    "a254dd793a0508c2": {"austral/docs/referencias.md"},
    "140bfdc9e1037ace": {"austral/docs/referencias.md"},
}
PATTERNS = {
    "material-privado": r"-----BEGIN (?:[A-Z0-9 ]+ )?(?:PRIVATE KEY|PKCS7|PKCS12)-----|-----BEGIN CERTIFICATE-----\s+[A-Za-z0-9+/]{32,}|PuTTY-User-Key-File-\d+:",
    "credencial": r"\b(?:gh[pours]_[A-Za-z0-9]{24,}|github_pat_\w{30,}|AIza[\w-]{30,}|(?:AKIA|ASIA)[0-9A-Z]{16}|xox[baprs]-[A-Za-z0-9-]{20,}|sk-[\w-]{28,}|eyJ[A-Za-z0-9_-]{12,}\.[\w-]{6,}\.[\w-]{14,}|otpauth://[^\s]{15,})",
    "literal": r"""(?i)\b(?:password|passphrase|passwd|client[_-]?secret|api[-_]?key|secret|(?:access_|refresh_|id_)?token|pwd|clave|contraseña)\b["']?\s*[:=]\s*[bBrR]?["'][^"'\n]{6,}["']""",
    "variable": r"""(?im)^\s*(?:export\s+|set\s+)?(?:\w+_)?(?:password|passwd|client_secret|secret|token|api_key|pwd)\s*[:=]\s*(?!true\b|false\b|null\b|none\b)[A-Za-z0-9+/_.!@-]{6,}={0,2}\s*$""",
    "cabecera": r"(?i)\b(?:authorization\s*:\s*(?:basic|bearer)\s+[a-z0-9+/_.-]{12,}|(?:cookie|set-cookie)\s*:\s*[\w.-]+=[a-z0-9+/_-]{12,})",
    "url": r"""(?i)(?:https?|s?ftp|ldaps?|postgres(?:ql)?|mysql|redis|mongodb)://[^/\s:@]+:[^/\s@]+@|[?&](?:access_token|id_token|signature|session|token|ticket|client_secret)=[\w.-]{6,}""",
    "perfil": r"(?i:\b[a-z]:[\\/]+(?:Users|Documents and Settings|Repositorios|home)[\\/]+[^<\s$%]+)|(?<![\w:])/(?:home|Users)/[\w.-]+/|\\\\(?:wsl\$|wsl\.localhost)\\",
    "equipo": r"(?i)\b(?:LAPTOP|DESKTOP)-[0-9a-z]{6,}\b|S-1-5-21-(?:\d+-){3}\d+",
    "correo": r"(?<![\w.+-])[\w.+-]{1,100}@[\w.-]{1,252}\.[a-zA-Z]{2,}",
    "red-interna": r"(?<![\w.])(?:10\.\d{1,3}|172\.(?:1[6-9]|2\d|3[01])|192\.168)\.\d{1,3}\.\d{1,3}(?![\w.])",
    "referencia-externa": r"^version https://git-lfs.github.com/spec/v1",
}
CHECKS = {key: re.compile(pattern) for key, pattern in PATTERNS.items()}


def digest(data):
    return hashlib.sha256(data).hexdigest()


def identifier(path):
    return digest(path.encode())[:12]


def findings(path, text):
    for rule, pattern in CHECKS.items():
        for match in pattern.finditer(text):
            value = match[0]
            if rule == "correo" and value.lower().endswith(
                (
                    ".invalid",
                    ".example",
                    ".test",
                    "@example.com",
                    "@example.org",
                    "@example.net",
                    "@users.noreply.github.com",
                    "@noreply.github.com",
                )
            ):
                continue
            if path in EXAMPLES.get(digest(value.encode())[:16], ()):
                continue
            yield rule, text.count("\n", 0, match.start()) + 1


def route(path):
    loc = PurePosixPath(path)
    if (
        not loc.parts
        or loc.is_absolute()
        or str(loc) != path
        or ".." in loc.parts
        or any(c in path for c in ":\\")
        or any(not c.isprintable() for c in path)
        or any(part.endswith((" ", ".")) for part in loc.parts)
    ):
        return "ruta"
    if any(item.casefold() in FORBIDDEN for item in loc.parts):
        return "carpeta-reservada"
    name = loc.name.casefold()
    if name.startswith(
        (".env.", ".npmrc", ".netrc", ".pypirc", "id_rsa", "id_ed25519")
    ) or name in {
        "cookies.json",
        "usuario.json",
        "accesos.jsonl",
        "storage-state.json",
        "storage_state.json",
        "credenciales.json",
        "secrets.json",
        "credentials.json",
        "sesion.json",
        "operador.json",
        "turno.json",
        "config.local.json",
        "keycloak.json",
        "ejecucion.txt",
    }:
        return "archivo-reservado"
    if (
        path not in FIXTURES
        and loc.name not in SPECIAL
        and loc.suffix.lower() not in TEXT | {".png", ".ico", ".woff2"}
    ):
        return "tipo-sin-revision"
    return None


def png(data):
    """No se decodifican píxeles. Delimitación, CRC, campos auxiliares y bytes anexados."""
    if data[:8] != b"\x89PNG\r\n\x1a\n":
        return False
    pos = 8
    while pos + 12 <= len(data):
        size = int.from_bytes(data[pos : pos + 4], "big")
        kind = data[pos + 4 : pos + 8]
        end = pos + 12 + size
        if end > len(data) or crc32(data[pos + 4 : end - 4]) != int.from_bytes(
            data[end - 4 : end], "big"
        ):
            return False
        if kind == b"IEND":
            return size == 0 and end == len(data)
        if kind == b"caBX":
            # Manifiesto de procedencia de la única lámina generada de portada.
            if digest(data) != "640090d0a1c1d567de8636bd6972990848bf751533747331e4c45c446022d517":
                return False
        elif kind not in {b"IHDR", b"PLTE", b"IDAT", b"pHYs", b"sRGB", b"gAMA", b"cHRM", b"tRNS"}:
            return False
        pos = end
    return False


def payload(path, data):
    if len(data) > LIMIT:
        yield "tamano", 0
        return
    if (
        data.startswith(
            (b"MZ", b"SQLite format 3\0", b"PK\x03\x04", b"\x1f\x8b", b"%PDF-", b"\x7fELF")
        )
        or data[4:8] == b"ftyp"
    ):
        yield "formato-privado", 0
        return
    if path.lower().endswith(".png") or data.startswith(b"\x89PNG"):
        if digest(data) == "295f7de2807ffaa001b20255b8a546e9a3662ee93052868e49d1b7a6553f5602":
            yield "captura-con-ruta-privada", 0
        if not png(data):
            yield "metadatos-png", 0
        return
    if path.lower().endswith((".woff2", ".ico")):
        if digest(data) not in APPROVED_BINARY:
            yield "binario-nuevo", 0
        return
    try:
        text = data.decode("utf8")
    except UnicodeDecodeError:
        yield "binario", 0
        return
    if "\0" in text:
        yield "binario", 0
    yield from findings(path, text)


class Git:
    """No usa filtros, red, cachés de paquetes ni identificadores remotos."""

    def __init__(self, root):
        self.root = root
        self.env = {
            **{k: v for k, v in os.environ.items() if not k.startswith("GIT_")},
            "GIT_OPTIONAL_LOCKS": "0",
            "GIT_NO_LAZY_FETCH": "1",
            "GIT_ALLOW_PROTOCOL": "",
            "GIT_TERMINAL_PROMPT": "0",
        }

    def get(self, *args):
        return subprocess.check_output(
            ["git", "--no-replace-objects", *args],
            cwd=self.root,
            env=self.env,
            stderr=subprocess.DEVNULL,
        )

    def index(self):
        result = {}
        for entry in self.get("ls-files", "--stage", "-z").split(b"\0"):
            if not entry:
                continue
            meta, name = entry.split(b"\t", 1)
            mode, oid, stage = meta.decode().split()
            if stage != "0":
                raise ValueError
            result[name.decode()] = (mode, oid)
        if not result or self.get("rev-parse", "--show-prefix").strip():
            raise ValueError
        return result

    def objects(self, ids):
        with subprocess.Popen(
            ["git", "--no-replace-objects", "cat-file", "--batch"],
            cwd=self.root,
            env=self.env,
            stdin=subprocess.PIPE,
            stdout=subprocess.PIPE,
            stderr=subprocess.DEVNULL,
        ) as p:
            try:
                for oid in ids:
                    p.stdin.write(oid.encode() + b"\n")
                    p.stdin.flush()
                    found, kind, size = p.stdout.readline().decode().split()
                    if found != oid:
                        raise ValueError
                    if int(size) > LIMIT:
                        left = int(size)
                        while left > 0:
                            chunk = p.stdout.read(min(left, 65536))
                            if not chunk:
                                raise ValueError
                            left -= len(chunk)
                        data = None
                    else:
                        data = p.stdout.read(int(size))
                    if p.stdout.read(1) != b"\n":
                        raise ValueError
                    yield oid, kind, data
            finally:
                p.stdin.close()
                if p.poll() is None and not p.stdout.closed:
                    p.stdout.close()
            if p.wait(timeout=30):
                raise ValueError

    def working(self, path):
        current = self.root
        for part in PurePosixPath(path).parts:
            current = current / part
            info = current.lstat()
            if (
                stat.S_ISLNK(info.st_mode)
                or getattr(info, "st_file_attributes", 0) & stat.FILE_ATTRIBUTE_REPARSE_POINT
            ):
                raise ValueError
        if not stat.S_ISREG(info.st_mode) or info.st_nlink != 1:
            raise ValueError
        if info.st_size > LIMIT:
            return None
        return current.read_bytes()


APPROVED_BINARY = {
    "bbf9c98cd56757d039466ec3bb9b2ce3406f768e4fb1f046c41cb7ce4b5f80b8",
    "e2291e842cf5af167122a22881a740c7f2dda7716f1e8cd76680264f4a859470",
    "6e618344335cc436ffd25deba4f4cb5a60ca6c3a4832e67f236ca43922f74eea",
}


def inspect(git, history=False, index_only=False):
    errors = set()
    counts = Counter()
    index = git.index()
    seen = {}
    files = {}
    author = set()

    def add(area, path, rule, line=0):
        errors.add((area, identifier(path), rule, line))

    def location(area, path, mode):
        if mode not in {"100644", "100755"}:
            add(area, path, "enlace-o-submodulo")
            return False
        if issue := route(path):
            add(area, path, issue)
            if issue in ("ruta", "carpeta-reservada"):
                return False
        for name, line in findings(path, path):
            add(area, path, name, line)
        return True

    def check_data(area, path, data):
        if data is None:
            add(area, path, "tamano")
            return
        key = (path, digest(data))
        if key in seen:
            return
        seen[key] = True
        for rule, line in payload(path, data):
            add(area, path, rule, line)

    def attach(path, oid):
        # Registrar el tipo de cada ruta incluso cuando dos archivos comparten blob.
        by_id.setdefault(oid, set()).add(path)

    by_id = {}
    for path, (mode, oid) in index.items():
        counts["rutas_indice"] += 1
        valid = location("indice", path, mode)
        attach(path, oid)
        if not index_only and valid:
            try:
                data = git.working(path)
            except (ValueError, OSError):
                add("arbol", path, "archivo-no-regular-o-ausente")
                continue
            check_data("arbol", path, data)
            if data is not None:
                files[path] = data
    staged = set(by_id)
    ids = set(staged)
    if history:
        if git.get("rev-parse", "--is-shallow-repository").strip() != b"false":
            raise ValueError
        commits = git.get("rev-list", "--all", "HEAD").decode().splitlines()
        if not commits:
            raise ValueError
        # Una referencia puede apuntar a un árbol que nunca se incorporó a un commit.
        extra = set()
        for item in git.get(
            "for-each-ref", "--format=%(objecttype) %(objectname) %(refname)"
        ).splitlines():
            kind, target, ref = item.decode().split(" ", 2)
            for rule, line in findings("", ref):
                add("referencia", ref, rule, line)
            if kind == "tag":
                target = git.get("rev-parse", target + "^{}").strip().decode()
                kind = git.get("cat-file", "-t", target).strip().decode()
            if kind == "tree":
                extra.add(target)
            if kind in {"tree", "blob"}:
                add("referencia", ref, "objeto-fuera-de-commit")
        counts["arboles_adicionales"] = len(extra)
        # No se confía en el único nombre que --objects atribuye a cada blob.
        paths = set()
        for rev in [*commits, *sorted(extra)]:
            entries = git.get("ls-tree", "-rz", rev).split(b"\0")
            for entry in entries:
                if not entry:
                    continue
                meta, name = entry.split(b"\t", 1)
                mode, kind, oid = meta.decode().split()
                path = name.decode()
                if (mode, path) not in paths:
                    paths.add((mode, path))
                    location("historia", path, mode)
                if kind == "blob":
                    attach(path, oid)
        ids.update(
            git.get("rev-list", "--objects", "--no-object-names", "--all", "HEAD")
            .decode()
            .splitlines()
        )
        counts["rutas_historicas"] = len(paths)
    for oid, kind, data in git.objects(sorted(ids)):
        counts[kind] += 1
        if kind == "tree":
            if data is None:
                add("historia", oid, "tamano")
            continue
        if kind == "blob":
            counts["png_unicos"] += int(bool(data and data.startswith(b"\x89PNG")))
            for path in sorted(by_id.get(oid, {"[blob]"})):
                current = oid in staged and index.get(path, ("", None))[1] == oid
                if current and index_only and data is not None:
                    files[path] = data
                check_data("indice" if current else "historia", path, data)
        else:
            check_data("historia", oid, data)
            if data:
                author.update(re.findall(rb"(?m)^(?:author|committer|tagger) ([^\n]+?>)", data))
    if history:
        counts["firmas_distintas"] = len(author)
    return files, dict(counts), errors


# Licencias de paquetes PyPI recogidas en el inventario anterior, ligadas a versión
# y hash. Cuando cambia el artefacto se requiere una revisión explícita.
VENDOR = {
    "socl/ui/vendor/d3-array.min.js": ("d3-array", "3.2.4", "ISC"),
    "socl/ui/vendor/d3-geo.min.js": ("d3-geo", "3.1.1", "ISC AND MIT"),
    "socl/ui/plex-sans.woff2": ("ibm-plex-sans", "5.3.1", "OFL-1.1"),
    "austral/ui/fonts/plex-sans.woff2": ("ibm-plex-sans-prototipo", "5.3.1", "OFL-1.1"),
    "austral/ui/fonts/plex-mono.woff2": ("ibm-plex-mono", "5.3.2", "OFL-1.1"),
}
WAZUH = "integraciones/wazuh/paquetes.sh"
# Recursos descargables de comprobación y servicios profesionales. Las entradas
# con versión resuelta en destino se documentan aparte en THIRD_PARTY_NOTICES.md.
EXTERNAL = [
    ("identidad/__init__.py", "keycloak", "26.8.2", 0, "Apache-2.0"),
    (
        "identidad/__init__.py",
        "temurin-jre21",
        "21.0.13.1+2",
        1,
        "GPL-2.0-only WITH Classpath-exception-2.0",
    ),
    (
        "continuidad/java17.py",
        "temurin-jre17",
        "17.0.21.1+2",
        0,
        "GPL-2.0-only WITH Classpath-exception-2.0",
    ),
    ("yamcs/ensayo.py", "yamcs-packet-viewer", "5.14.2", 0, "AGPL-3.0-only"),
    ("yamcs/servidor/__init__.py", "yamcs", "5.14.2", 0, "AGPL-3.0-only"),
    ("yamcs/servidor/__init__.py", "ecj", "3.38.0", 1, "EPL-2.0"),
    ("laboratorio/linux.py", "ubuntu-wsl-amd64", "24.04.5", 0, None),
    ("zabbix/paquetes.sh", "zabbix-release", "7.0-4+ubuntu24.04", 0, None),
    ("zabbix/contraste.py", "zabbix-agent-windows-archive", "7.0.32", 0, "AGPL-3.0-only"),
    ("zabbix/contraste.py", "zabbix-sender-windows", "7.0.32", 1, "AGPL-3.0-only"),
]


def dependency(
    name, version, source, raw, *, purl=None, license_name=None, kind="library", scope="required"
):
    if not re.fullmatch(r"[\w@/._+-]+", name) or not re.fullmatch(r"[\w.+~:-]+", version):
        raise ValueError
    if not re.fullmatch(r"[a-f0-9]{64}(?:[a-f0-9]{64})?", raw):
        raise ValueError
    algo = "SHA-256" if len(raw) == 64 else "SHA-512"
    result = {
        "type": kind,
        "name": name,
        "version": version,
        "scope": scope,
        "bom-ref": purl or f"{name}@{version}",
        "hashes": [{"alg": algo, "content": raw}],
        "properties": [{"name": "socl:source", "value": source}],
    }
    if purl:
        result["purl"] = purl
    if license_name:
        if not re.fullmatch(r"[A-Za-z0-9.+() -]{1,160}", license_name):
            raise ValueError
        result["licenses"] = [{"license": {"name": license_name}}]
    return result


def inventory(files):
    items = []

    def source(path):
        return files[path].decode("utf-8-sig")

    recorded = {
        row["purl"]: row
        for row in json.loads(source("docs/etapa8/componentes.cdx.json"))["components"]
    }
    for line in source("requirements.txt").splitlines():
        match = re.fullmatch(r"([a-zA-Z0-9_.-]+)==([\w.+-]+)\s+--hash=sha256:([a-f0-9]{64})", line)
        if not match:
            raise ValueError
        name, version, sha = match.groups()
        name = re.sub(r"[-_.]+", "-", name).lower()
        purl = "pkg:pypi/" + name + "@" + version
        old = recorded[purl]
        if old["hashes"] != [dict(alg="SHA-256", content=sha)]:
            raise ValueError
        items.append(
            dependency(
                name,
                version,
                "requirements.txt",
                sha,
                purl=purl,
                license_name=old["licenses"][0]["license"]["name"],
            )
        )
    npm = json.loads(source("package-lock.json"))["packages"]
    manifest = json.loads(source("package.json"))
    for field in ("dependencies", "devDependencies"):
        if manifest[field] != npm[""][field]:
            raise ValueError
        if any(npm["node_modules/" + mod]["version"] != v for mod, v in manifest[field].items()):
            raise ValueError
    for path, row in npm.items():
        if not path:
            continue
        name = path.rsplit("node_modules/", 1)[1]
        version = row["version"]
        if not row["resolved"].startswith("https://registry.npmjs.org/") or not row[
            "integrity"
        ].startswith("sha512-"):
            raise ValueError
        raw = base64.b64decode(row["integrity"][7:], validate=True)
        if len(raw) != 64:
            raise ValueError
        scope = "excluded" if row.get("dev") else "optional" if row.get("optional") else "required"
        items.append(
            dependency(
                name,
                version,
                "package-lock.json",
                raw.hex(),
                purl="pkg:npm/" + quote(name) + "@" + quote(version),
                scope=scope,
                license_name=row["license"],
            )
        )
    deb = "integraciones/directorio/paquetes.json"
    for name, row in json.loads(source(deb))["packages"].items():
        if row["Package"] != name:
            raise ValueError
        version = row["Version"]
        items.append(
            dependency(
                name,
                version,
                deb,
                row["SHA256"],
                scope="optional",
                purl="pkg:deb/ubuntu/" + quote(name) + "@" + quote(version) + "?distro=noble",
            )
        )
    for path, (name, ver, lic) in VENDOR.items():
        items.append(
            dependency(
                name,
                ver,
                path,
                digest(files[path]),
                kind="file",
                license_name=lic,
                scope="excluded" if path.startswith("austral/") else "required",
            )
        )
        if name == "d3-array":
            items[-1]["properties"].append(
                {"name": "socl:embedded", "value": "internmap@2.0.3 (ISC)"}
            )
    setup = "scripts/preparar.ps1"
    # Inventariar las descargas, no las huellas internas de los árboles descomprimidos.
    archives = re.findall(r"Url = '([^']+)'\s+SHA256 = '([a-f0-9]{64})'", source(setup))
    if len(archives) != 2:
        raise ValueError
    for (url, sha), name, version, expected in zip(
        archives,
        ("cpython-windows-x64-astral", "nodejs-windows-x64"),
        ("3.12.16+20261211", "26.15.0"),
        (
            "https://github.com/astral-sh/python-build-standalone/releases/download/20261211/"
            "cpython-3.12.16%2B20261211-x86_64-pc-windows-msvc-install_only.tar.gz",
            "https://nodejs.org/dist/v26.15.0/node-v26.15.0-win-x64.zip",
        ),
        strict=True,
    ):
        if url != expected:
            raise ValueError
        item = dependency(name, version, setup, sha, kind="application", scope="optional")
        item["externalReferences"] = [{"type": "distribution", "url": url}]
        items.append(item)
    for path, name, version, position, lic in EXTERNAL:
        path = "integraciones/" + path
        text = source(path)
        if version not in text:
            raise ValueError
        sha = re.findall(r"\b[a-f0-9]{64}\b", text)[position]
        items.append(
            dependency(
                name, version, path, sha, kind="application", license_name=lic, scope="optional"
            )
        )
    matched = re.findall(r"(?m)^([a-f0-9]{64})  (\S+)$", source(WAZUH))
    if len(matched) != 6:
        raise ValueError
    for sha, item in matched:
        if item.endswith(".deb"):
            name, version, _ = item.split("_")
        elif item == "wazuh-template.json":
            name, version = "wazuh-template", "4.14.11"
        elif item == "wazuh-filebeat-0.5.tar.gz":
            name, version = "wazuh-filebeat", "0.5"
        else:
            raise ValueError
        items.append(dependency(name, version, WAZUH, sha, scope="optional", kind="file"))
    if len({row["bom-ref"] for row in items}) != len(items):
        raise ValueError
    return {
        "bomFormat": "CycloneDX",
        "specVersion": "1.6",
        "version": 1,
        "metadata": {
            "component": {"type": "application", "name": "SOC-L", "version": "0.1.0-alpha"}
        },
        "components": sorted(items, key=lambda x: x["bom-ref"]),
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--raiz", type=Path, default=Path(__file__).resolve().parents[1])
    parser.add_argument(
        "--historia", action="store_true", help="Todas las referencias, sin clon superficial"
    )
    parser.add_argument(
        "--indice",
        action="store_true",
        help="Omitir los cambios no preparados de archivos rastreados",
    )
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--sbom", action="store_true", help="Fallar si el inventario no coincide")
    mode.add_argument(
        "--emitir-sbom", action="store_true", help="Mostrar sólo el inventario regenerado"
    )
    args = parser.parse_args()
    try:
        files, counts, errors = inspect(Git(args.raiz.resolve()), args.historia, args.indice)
        if args.sbom or args.emitir_sbom:
            generated = inventory(files)
            if args.emitir_sbom:
                print(json.dumps(generated, indent=2))
                return 0
            counts["componentes"] = len(generated["components"])
            if SBOM not in files or json.loads(files[SBOM]) != generated:
                errors.add(("arbol", identifier(SBOM), "inventario-desactualizado", 0))
        print(
            json.dumps(
                dict(
                    cobertura=counts,
                    hallazgos=len(errors),
                    clases=dict(Counter(e[2] for e in sorted(errors))),
                    detalle=sorted(errors)[:50],
                ),
                ensure_ascii=True,
            )
        )
        return int(bool(errors))
    except (
        OSError,
        ValueError,
        KeyError,
        IndexError,
        TypeError,
        RuntimeError,
        subprocess.SubprocessError,
    ):
        print(
            json.dumps(
                {
                    "error": "No se pudo comprobar Git o el inventario. Revisar referencias, cobertura y archivos de bloqueo."
                }
            )
        )
        return 2


if __name__ == "__main__":
    sys.exit(main())
