"""Contraste sin descargas con zabbix_sender 7.0.32 para Windows AMD64."""

import hashlib
import json
import os
import subprocess
import sys
import zipfile
from pathlib import Path

from socl.ubicacion import en_unidad_local
from tests.test_conectores import GOOD, receiver

from .sender import send

HERE = Path(__file__).resolve().parent
HOME = HERE.parents[1] / ".local" / "etapa3" / "zabbix"
ZIP = "zabbix_agent-7.0.32-windows-amd64.zip"
EXE = "zabbix_sender.exe"
ZIP_SHA = "ad12c94cd2498ab17d704e22408f42513c25dbcb2813b6f8124c1c921dc448d3"
EXE_SHA = "61fbbe42ef9f25fa4b1f42d4dbd7cd715f0deca36512c295d217e7dfb932d756"


def require(condition, message):
    if not condition:
        raise ValueError(message)


def verify():
    require(
        en_unidad_local(HOME) and HOME.resolve() == HOME,
        "Se requiere la ruta local en la unidad del proyecto.",
    )
    for name, digest in ((ZIP, ZIP_SHA), (EXE, EXE_SHA)):
        path = HOME / name
        require(
            path.is_file() and path.resolve() == path and path.stat().st_nlink == 1,
            f"Falta el recurso regular sin enlaces {path}.",
        )
        with path.open("rb") as stream:
            actual = hashlib.file_digest(stream, "sha256").hexdigest()
        require(actual == digest, f"SHA-256 inesperado en {name}.")
    with zipfile.ZipFile(HOME / ZIP) as archive:
        require(
            archive.read("bin/" + EXE) == (HOME / EXE).read_bytes(),
            "El ejecutable difiere del ZIP.",
        )
    require(not any(HOME.glob("*.dll")), "Revisá las bibliotecas ajenas al ensayo.")


def official(port, line):
    env = {k: os.environ[k] for k in ("SystemRoot", "WINDIR")}
    env["PATH"] = str(Path(env["SystemRoot"]) / "System32")
    for key in ("HOME", "USERPROFILE", "LOCALAPPDATA", "APPDATA", "TEMP", "TMP", "TMPDIR"):
        env[key] = str(HOME)
    return subprocess.run(
        [str(HOME / EXE), "-z", "127.0.0.1", "-p", str(port), "-T", "-i", "-"],
        cwd=HOME,
        env=env,
        input=line,
        capture_output=True,
        timeout=8,
        creationflags=subprocess.CREATE_NO_WINDOW,
    ).returncode


def main():
    verify()
    sample = json.loads((HERE / "metricas-prueba.json").read_bytes())
    text = json.dumps(sample, separators=(",", ":"))
    stamp = sample["values"]["heartbeat"]
    line = f"SOCL-etapa3 socl.snapshot {stamp} {text}\n".encode()
    failed = {
        "response": "success",
        "info": "processed: 0; failed: 1; total: 1; seconds spent: 0.001",
    }
    for ack, expected in ((GOOD, 0), (failed, 2)):
        with receiver(ack) as (port, requests):
            result = official(port, line)
            require(result == expected, f"El cliente de referencia devolvió {result}.")
            try:
                send(sample, "SOCL-etapa3", port)
            except ValueError:
                require(expected == 2, "El cliente local rechazó la confirmación.")
            else:
                require(expected == 0, "Se confirmó una entrega fallida.")
        require(len(requests) == 2, "Se requieren dos mensajes por comparación.")
        for peer, magic, reserved, packet in requests:
            require((peer, magic, reserved) == ("127.0.0.1", b"ZBXD\x01", 0), "Cabecera distinta.")
            require(set(packet) == {"request", "data", "clock", "ns"}, "Estructura distinta.")
            require(packet["request"] == "sender data", "Tipo de mensaje distinto.")
            require(type(packet["clock"]) is int and 0 <= packet["ns"] < 10**9, "Reloj inválido.")
            require(
                packet["data"]
                == [{"host": "SOCL-etapa3", "key": "socl.snapshot", "value": text, "clock": stamp}],
                "Dato o destino distinto.",
            )
        print(
            f"Zabbix sender 7.0.32 y SOCL · {len(text)} bytes de valor coincidentes · código {result}"
        )


if __name__ == "__main__":
    try:
        main()
    except (OSError, ValueError, subprocess.SubprocessError, zipfile.BadZipFile) as exc:
        sys.exit(f"Falló el contraste con Zabbix sender. {exc}")
