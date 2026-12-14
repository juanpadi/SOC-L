"""Custodia local en Windows. Datos DPAPI del usuario actual, sin ámbito de equipo."""

import ctypes
import json
import secrets
import sys
from ctypes import wintypes
from getpass import getpass
from pathlib import Path

from socl.ubicacion import en_unidad_local

ROOT = Path(__file__).resolve().parents[2]
BASE = ROOT / ".local" / "custodia"
RESCUE = BASE / "rescate.dpapi"


class Blob(ctypes.Structure):
    _fields_ = [("length", wintypes.DWORD), ("data", ctypes.c_void_p)]


def _dpapi(data, purpose, *, opening):
    if not data or not purpose:
        raise ValueError("Datos incompletos.")
    api = ctypes.WinDLL("crypt32", use_last_error=True)
    kernel = ctypes.WinDLL("kernel32", use_last_error=True)
    fn = api.CryptUnprotectData if opening else api.CryptProtectData
    ptr = ctypes.POINTER(Blob)
    fn.argtypes = [ptr, ctypes.c_void_p, ptr, ctypes.c_void_p, ctypes.c_void_p, wintypes.DWORD, ptr]
    fn.restype = wintypes.BOOL
    kernel.LocalFree.argtypes = [ctypes.c_void_p]
    kernel.LocalFree.restype = ctypes.c_void_p
    buf = ctypes.create_string_buffer(data)
    extra = ctypes.create_string_buffer(purpose)
    raw = Blob(len(data), ctypes.addressof(buf))
    context = Blob(len(purpose), ctypes.addressof(extra))
    out = Blob()
    try:
        # CRYPTPROTECT_UI_FORBIDDEN. Sin CRYPTPROTECT_LOCAL_MACHINE.
        if not fn(raw, None, context, None, None, 1, out):
            raise OSError("DPAPI no pudo validar los datos con el perfil actual.")
        return ctypes.string_at(out.data, out.length)
    finally:
        ctypes.memset(raw.data, 0, raw.length)
        if out.data:
            ctypes.memset(out.data, 0, out.length)
            kernel.LocalFree(out.data)


def protect(data, purpose):
    return _dpapi(data, purpose, opening=False)


def recover(data, purpose):
    return _dpapi(data, purpose, opening=True)


def private(directory):
    from integraciones.laboratorio.__main__ import protect as acl

    if (
        not en_unidad_local(directory)
        or directory.resolve() != directory
        or not directory.is_relative_to(ROOT / ".local")
        or directory == ROOT / ".local"
    ):
        raise ValueError(
            "Se requiere un destino privado sin enlaces bajo .local en la unidad del proyecto."
        )
    directory.mkdir(parents=True, exist_ok=True)
    acl([directory])
    return directory


def _target():
    private(BASE)
    if (
        RESCUE.resolve() != RESCUE
        or RESCUE.is_symlink()
        or (RESCUE.exists() and RESCUE.stat().st_nlink != 1)
    ):
        raise ValueError("No se admite una ruta de custodia enlazada.")
    return RESCUE


def save_rescue(name, password, *, replace=False):
    from socl.web import ACCOUNT

    if not ACCOUNT.fullmatch(name) or not 12 <= len(password) <= 256:
        raise ValueError("Formato de cuenta inválido.")
    dest = _target()
    if dest.exists() and not replace:
        raise FileExistsError("Ya existe un acceso en custodia.")
    data = json.dumps([name, password]).encode()
    encrypted = protect(data, b"socl.rescate.v1")
    tmp = dest.with_suffix("." + secrets.token_hex(8))
    try:
        with tmp.open("xb") as out:
            out.write(encrypted)
        if not secrets.compare_digest(recover(tmp.read_bytes(), b"socl.rescate.v1"), data):
            raise OSError("La comprobación de custodia falló.")
        if replace:
            tmp.replace(dest)
        else:
            tmp.rename(dest)
    finally:
        tmp.unlink(missing_ok=True)


def read_rescue():
    return json.loads(recover(_target().read_bytes(), b"socl.rescate.v1"))


def interactive(action):
    if not sys.stdin.isatty() or not sys.stdout.isatty():
        raise ValueError("Se requiere una terminal interactiva privada.")
    if action == "guardar":
        name = input("Cuenta de rescate: ").strip()
        password = getpass("Contraseña: ")
        if password != getpass("Repetí la contraseña: "):
            raise ValueError("No coincidieron los valores.")
        exists = _target().exists()
        if exists and input("¿Actualizar la copia en custodia? [s/N] ").strip().lower() != "s":
            raise ValueError("Cancelado.")
        save_rescue(name, password, replace=exists)
        print("Custodia actualizada. La cuenta del escenario no cambió.")
    elif action == "ver":
        if input("¿Mostrar el acceso en esta terminal privada? [s/N] ").strip().lower() != "s":
            return
        user, password = read_rescue()
        print("Usuario", user, "\nContraseña", password)
    else:
        raise ValueError("Acción de custodia incorrecta.")
