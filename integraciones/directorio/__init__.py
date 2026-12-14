"""Directorio opcional. La operación habitual de SOCL no importa este módulo."""

import hashlib
import json
import re
import shutil
import subprocess
import tarfile
import tempfile
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from integraciones.continuidad.custodia import ROOT, private
from integraciones.identidad import BASE as FEDERATION
from integraciones.identidad import PACKAGES
from integraciones.laboratorio import linux
from socl.ubicacion import en_unidad_local

HERE = Path(__file__).resolve().parent
BASE = ROOT / ".local/etapa8/directorio"
IMAGE = linux.BASE / linux.IMAGE
KC = FEDERATION / Path(PACKAGES[0][0]).name
INDEX = HERE / "paquetes.json"
MIRROR = "https://archive.ubuntu.com/ubuntu/"
# Se fija la representación canónica para permitir CRLF o LF en el checkout.
PIN = "578774ba24d2b9dfc8ca96c2a5c3d37642e5c3e49a4d5b91a169c188ddf740bf"


def check(value, msg="Directorio opcional no verificado."):
    if not value:
        raise ValueError(msg)


def safe(path):
    check(
        en_unidad_local(path)
        and path.is_relative_to(ROOT)
        and path.resolve() == path
        and not path.is_symlink()
        and not path.is_junction()
        and not (path.is_file() and path.stat().st_nlink != 1),
        "Directorio fuera de la unidad local o enlazado.",
    )
    return path


def verify(path, digest):
    with safe(path).open("rb") as src:
        check(
            hashlib.file_digest(src, "sha256").hexdigest() == digest,
            "Hash incorrecto de " + path.name,
        )
    return path


def environment():
    import winreg

    safe(BASE)
    folder = safe(linux.BASE / "linux")
    check(
        safe(folder / "ext4.vhdx").is_file(),
        "Falta el volumen de SOCL-Lab en la unidad del proyecto.",
    )
    matches = []
    with winreg.OpenKey(
        winreg.HKEY_CURRENT_USER, r"Software\Microsoft\Windows\CurrentVersion\Lxss"
    ) as key:
        for n in range(winreg.QueryInfoKey(key)[0]):
            with winreg.OpenKey(key, winreg.EnumKey(key, n)) as record:
                try:
                    name = winreg.QueryValueEx(record, "DistributionName")[0]
                except FileNotFoundError:
                    continue
                if name == linux.DISTRO:
                    base = winreg.QueryValueEx(record, "BasePath")[0].removeprefix("\\\\?\\")
                    matches.append((Path(base), winreg.QueryValueEx(record, "Version")[0]))
    check(matches == [(folder, 2)], "SOCL-Lab debe corresponder al volumen WSL2 del proyecto.")
    check(linux.DISTRO in linux.distros(running=True), "Requiere SOCL-Lab activo.")
    verify(IMAGE, linux.HASH)
    verify(KC, PACKAGES[0][1])


def signed():
    environment()
    wanted = {"usr/share/keyrings/ubuntu-archive-keyring.gpg", "var/lib/dpkg/status"}
    blobs = {}
    with tarfile.open(IMAGE, "r|gz") as incoming:
        for item in incoming:
            name = item.name.removeprefix("./")
            if name in wanted:
                check(item.isfile())
                blobs[name] = incoming.extractfile(item).read()
                if blobs.keys() == wanted:
                    break
    key = blobs["usr/share/keyrings/ubuntu-archive-keyring.gpg"]
    raw = str(len(key)).encode() + b"\n" + key + blobs["var/lib/dpkg/status"]
    cmd = linux.WSL + [
        "unshare",
        "--net",
        "/usr/bin/python3",
        "-IB",
        "-c",
        (HERE / "indice.py").read_text("utf8"),
    ]
    output = subprocess.run(cmd, input=raw, stdout=subprocess.PIPE, check=True, timeout=90)
    return json.loads(output.stdout)


def validate(row):
    check(
        re.fullmatch(
            r"pool/(main|universe)/[a-z0-9]+/[a-z0-9][a-z0-9.+-]*/[a-z0-9_.+~-]+_(amd64|all)\.deb",
            row["Filename"],
        )
        and re.fullmatch("[0-9a-f]{64}", row["SHA256"])
        and 0 < int(row["Size"]) <= 150_000_000,
        "Paquete Ubuntu no admitido.",
    )
    return row["Filename"]


class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


def package(row, download=False):
    rel = validate(row)
    path = safe(BASE / Path(rel).name)
    digest = row["SHA256"]
    if download and not path.exists():
        url = MIRROR + rel
        with tempfile.TemporaryDirectory(dir=BASE) as tmp:
            dst = Path(tmp) / path.name
            opener = urllib.request.build_opener(NoRedirect())
            with dst.open("xb") as dest, opener.open(url, timeout=90) as response:
                check(response.url == url, "Origen inesperado.")
                n = int(row["Size"])
                while n:
                    data = response.read(min(1 << 20, n))
                    check(data, "Descarga incompleta.")
                    dest.write(data)
                    n -= len(data)
                check(not response.read(1))
            verify(dst, digest).rename(path)
    return verify(path, digest)


def manifest():
    value = json.loads(safe(INDEX).read_bytes())
    check(
        hashlib.sha256(json.dumps(value, sort_keys=True).encode()).hexdigest() == PIN,
        "Manifiesto sin verificar.",
    )
    return value


def prepare():
    environment()
    rows = manifest()["packages"].values()
    for row in rows:
        validate(row)
    private(safe(BASE))
    check(
        shutil.disk_usage(BASE).free >= 6 * (1 << 30),
        "Se requieren 6 GiB libres en la unidad del proyecto.",
    )
    with ThreadPoolExecutor(max_workers=3) as pool:
        list(pool.map(lambda r: package(r, True), rows))
    return len(rows)
