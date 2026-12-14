"""Unidad fija de la instalación. Cada consumidor verifica su subárbol y sus enlaces."""

import ctypes
import os
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]


def en_unidad_local(path: Path) -> bool:
    return (
        os.name == "nt"
        and path.is_absolute()
        and len(RAIZ.drive) == 2
        and path.drive.casefold() == RAIZ.drive.casefold()
        and ctypes.windll.kernel32.GetDriveTypeW(RAIZ.anchor) == 3  # DRIVE_FIXED
    )
