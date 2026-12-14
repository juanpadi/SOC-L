"""Paquetes autenticados y cifrados con apertura exclusivamente en un destino nuevo."""

import hashlib
import json
import os
import re
import secrets
import tempfile
import zipfile
from contextlib import contextmanager
from pathlib import Path, PurePosixPath

from cryptography.exceptions import InvalidTag
from cryptography.hazmat.primitives.ciphers import Cipher, algorithms, modes
from cryptography.hazmat.primitives.ciphers.aead import AESGCM
from cryptography.hazmat.primitives.kdf.scrypt import Scrypt

from socl.ubicacion import en_unidad_local

from .custodia import ROOT, private, protect, recover

BASE = ROOT / ".local" / "etapa5"
MAGIC = b"SOCL-5\x00\x01"
WRAP = b"socl.copia.v1"
CHUNK = 1024 * 1024


def safe(path):
    if (
        not en_unidad_local(BASE)
        or not path.is_relative_to(BASE)
        or path.resolve() != path
        or ".." in path.parts
        or path.is_symlink()
        or path.is_junction()
        or (path.is_file() and path.stat().st_nlink != 1)
    ):
        raise ValueError("Se requiere un archivo exclusivo en la unidad del proyecto sin enlaces.")
    return path


def named(folder, name):
    if (
        not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_-]{0,39}", name)
        or Path(name).is_reserved()
        or folder not in ("copias", "restauraciones", "previos")
    ):
        raise ValueError("Identificador de copia inválido.")
    return safe(BASE / folder / name)


def _check_name(name):
    parts = PurePosixPath(name).parts
    if (
        not parts
        or name != PurePosixPath(name).as_posix()
        or PurePosixPath(name).is_absolute()
        or any(
            p in (".", "..")
            or p.endswith((".", " "))
            or Path(p).is_reserved()
            or any(ord(c) < 32 or c in ':\\*?"<>|' for c in p)
            for p in parts
        )
    ):
        raise ValueError("Ruta de respaldo inválida.")


def _derive(phrase, salt):
    if len(phrase) < 20:
        raise ValueError("Se requiere una frase de recuperación de al menos 20 caracteres.")
    return Scrypt(salt=salt, length=32, n=2**17, r=8, p=1).derive(phrase.encode())


def portable(folder, phrase):
    key = _key(folder, None)
    salt, nonce = os.urandom(16), os.urandom(12)
    binding = WRAP + salt
    ciphertext = AESGCM(_derive(phrase, salt)).encrypt(nonce, key, binding)
    path = safe(folder / "recuperacion.scrypt")
    with path.open("xb") as out:
        out.write(salt + nonce + ciphertext)
    if not secrets.compare_digest(_key(folder, phrase), key):
        raise OSError("Falló la verificación de la clave portable.")


def _key(folder, phrase):
    if phrase is None:
        return recover(safe(folder / "clave.dpapi").read_bytes(), WRAP)
    blob = safe(folder / "recuperacion.scrypt").read_bytes()
    if len(blob) != 76:
        raise ValueError("Envoltura de recuperación inválida.")
    salt = blob[:16]
    return AESGCM(_derive(phrase, salt)).decrypt(blob[16:28], blob[28:], WRAP + salt)


def _seal(source, target, key):
    nonce = os.urandom(12)
    encrypt = Cipher(algorithms.AES(key), modes.GCM(nonce)).encryptor()
    encrypt.authenticate_additional_data(MAGIC)
    with source.open("rb") as src, target.open("xb") as out:
        out.write(MAGIC + nonce)
        while data := src.read(CHUNK):
            out.write(encrypt.update(data))
        out.write(encrypt.finalize() + encrypt.tag)
        out.flush()
        os.fsync(out.fileno())


def _unseal(source, dest, key):
    with source.open("rb") as src, dest.open("xb") as out:
        size = source.stat().st_size - len(MAGIC) - 12 - 16
        if size <= 0 or src.read(len(MAGIC)) != MAGIC:
            raise ValueError("Cabecera de copia inválida.")
        nonce = src.read(12)
        src.seek(-16, os.SEEK_END)
        tag = src.read(16)
        decrypt = Cipher(algorithms.AES(key), modes.GCM(nonce, tag)).decryptor()
        decrypt.authenticate_additional_data(MAGIC)
        src.seek(len(MAGIC) + 12)
        while size:
            block = src.read(min(CHUNK, size))
            if not block:
                raise ValueError("Copia truncada.")
            out.write(decrypt.update(block))
            size -= len(block)
        out.write(decrypt.finalize())


def _readback(archive, output=None):
    with zipfile.ZipFile(archive) as package:
        names = package.namelist()
        if len(set(n.casefold() for n in names)) != len(names) or "indice.json" not in names:
            raise ValueError("Inventario duplicado o ausente.")
        manifest = json.loads(package.read("indice.json"))
        files = manifest["files"]
        if manifest["schema"] != "socl.continuidad.v1" or sorted([*files, "indice.json"]) != sorted(
            names
        ):
            raise ValueError("Inventario incoherente.")
        for name, expected in files.items():
            _check_name(name)
            info = package.getinfo(name)
            if info.is_dir() or expected["bytes"] != info.file_size:
                raise ValueError("Tamaño inconsistente.")
            digest = hashlib.sha256()
            with package.open(info) as source:
                if output is not None:
                    path = safe(output / name)
                    path.parent.mkdir(exist_ok=True, parents=True)
                    with path.open("xb") as out:
                        while data := source.read(CHUNK):
                            digest.update(data)
                            out.write(data)
                else:
                    digest = hashlib.file_digest(source, "sha256")
            if digest.hexdigest() != expected["sha256"]:
                raise ValueError("Huella inválida en copia.")
        return manifest


@contextmanager
def temp():
    private(safe(BASE))
    with tempfile.TemporaryDirectory(prefix="trabajo-", dir=BASE) as folder:
        yield private(Path(folder))


def open_backup(folder, output=None, phrase=None):
    safe(folder)
    if output is not None and safe(output).exists():
        raise FileExistsError("El destino debe ser nuevo.")
    with temp() as work:
        raw = work / "copia.zip"
        try:
            _unseal(safe(folder / "centro.aes"), raw, _key(folder, phrase))
        except InvalidTag:
            raise ValueError("Copia alterada o frase incorrecta.") from None
        if output is None:
            return _readback(raw)
        stage = private(work / "archivos")
        result = _readback(raw, stage)
        output.parent.mkdir(parents=True, exist_ok=True)
        stage.rename(output)
        return result


def create(source, dest, metadata):
    if safe(dest).exists():
        raise FileExistsError("Ya existe esa copia.")
    with temp() as work:
        raw = work / "copia.zip"
        stage = private(work / "salida")
        files = {}
        with zipfile.ZipFile(raw, "x", allowZip64=True) as package:
            for item in sorted(safe(source).rglob("*")):
                if safe(item).is_dir():
                    continue
                name = item.relative_to(source).as_posix()
                _check_name(name)
                if name == "indice.json":
                    raise ValueError("Ruta reservada.")
                with item.open("rb") as f:
                    digest = hashlib.file_digest(f, "sha256").hexdigest()
                files[name] = dict(bytes=item.stat().st_size, sha256=digest)
                package.write(item, name)
            if not files:
                raise ValueError("No se admiten copias vacías.")
            package.writestr(
                "indice.json",
                json.dumps(
                    dict(schema="socl.continuidad.v1", metadata=metadata, files=files),
                    sort_keys=True,
                ),
            )
        key = os.urandom(32)
        (stage / "clave.dpapi").write_bytes(protect(key, WRAP))
        _seal(raw, stage / "centro.aes", key)
        raw.unlink()
        verified = open_backup(stage)
        if verified["files"] != files:
            raise ValueError("La verificación de retorno no coincide.")
        dest.parent.mkdir(parents=True, exist_ok=True)
        stage.rename(dest)
        return dict(files=len(files), bytes=(dest / "centro.aes").stat().st_size)
