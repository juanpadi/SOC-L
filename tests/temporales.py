"""Aislamiento de archivos efímeros de las pruebas de Windows."""

import tempfile
import time


class TemporaryDirectory(tempfile.TemporaryDirectory):
    def cleanup(self):
        # En Windows, una baja pendiente puede impedir rmdir aun tras un unlink exitoso.
        # Sólo se reintenta la limpieza. Un directorio ocupado sigue fallando.
        for attempt in range(4):
            try:
                return super().cleanup()
            except OSError as error:
                if getattr(error, "winerror", None) != 145 or attempt == 3:
                    raise
                time.sleep(0.05 * (attempt + 1))
