"""Ensayo con el JRE y paquetes de ingeniería ya instalados. Sin conexión, servidor ni cuentas."""

import time
from pathlib import Path
from unittest.mock import patch

from integraciones.continuidad.custodia import private
from integraciones.yamcs.avanzado import instancia as y
from tests.temporales import TemporaryDirectory


def main():
    with TemporaryDirectory(dir=private(y.BASE / "verificacion")) as temp:
        home = Path(temp)
        java, env = y.servidor._java(home)
        y.check(Path(java[0]).resolve() == y.HOME / "bin/java.exe", "Falta el JRE privado.")
        for name in ("lib", "classes", "home", "tmp", "etc", "cache"):
            (home / name).mkdir()
        # Ejecutar ECJ sin simular su resultado. El espía sólo cuenta invocaciones.
        with patch.object(y.subprocess, "run", wraps=y.subprocess.run) as run:
            original = None
            for trial, expected in (
                ("inicio", 1),
                ("reuso", 1),
                ("alteración", 2),
                ("ausencia", 3),
            ):
                item = home / "classes" / "Canal.class"
                if trial == "alteración":
                    item.write_bytes(b"clase-fallida")
                if trial == "ausencia":
                    item.unlink()
                start = time.perf_counter()
                cp = y._classpath(home, java, env)
                elapsed = time.perf_counter() - start
                fingerprint = y._digest((home / "classes").iterdir())
                y.check(fingerprint == y.BUILD_OUTPUT, "La compilación difiere de la referencia.")
                if original is None:
                    original = cp
                y.check(cp == original and run.call_count == expected, "Revisá la caché ECJ.")
                print(
                    trial, round(elapsed, 3), "s · invocaciones acumuladas de ECJ", run.call_count
                )


if __name__ == "__main__":
    main()
