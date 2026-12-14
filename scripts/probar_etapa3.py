"""Aceptación obligatoria del visor oficial. Sin red, instalación ni cuentas persistentes."""

import json
import subprocess
import sys
from contextlib import closing
from datetime import UTC, datetime
from pathlib import Path
from tempfile import TemporaryDirectory

from integraciones.yamcs.ensayo import LOCAL, ROOT, check, digest, local, viewer
from socl.archive import Archive
from socl.mission import Mission
from socl.telemetria import exportar_tm
from tests.test_referencia import REFERENCE, TMP, checkpoints

BINARY_HASH = "ea15fbdff0a6e694108851b11e08dccd9dfb0e2c8b700c50cc35573d8f1e652d"


def main():
    output = local(LOCAL / "validaciones" / datetime.now(UTC).strftime("etapa3-%Y%m%d-%H%M%S-%f"))
    local(TMP).mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(dir=TMP, prefix="interoperabilidad-") as tmp:
        mission = Path(tmp) / "simulacion"
        batch = Path(tmp) / "lote"
        with closing(Mission(Archive(mission), modular=True)) as engine:
            check(list(checkpoints(engine)) == REFERENCE, "serie canónica de Meridiano")
        before = {p.name: digest(p) for p in mission.iterdir()}
        with closing(Archive(mission)) as store:
            metadata = exportar_tm(store, batch, "aceptacion")
        check(metadata["files"]["telemetria.bin"]["sha256"] == BINARY_HASH, "vector de 180 TM")
        result = viewer(batch, output)
        check(result["same_utc_pairs"] == [[31, 32], [62, 63], [93, 94]], "muestras simultáneas")
        check(result["fields"] == 3420, "19 parámetros en 180 paquetes")
        # Segundo lector nativo, sin el visor. Instancia efímera de sólo lectura.
        instance_test = ROOT / "integraciones" / "yamcs" / "instancia" / "ensayar.py"
        trial = subprocess.run(
            [sys.executable, "-I", "-B", str(instance_test), str(batch / "telemetria.bin")],
            check=True,
            stdout=subprocess.PIPE,
            timeout=120,
        )
        instance = json.loads(trial.stdout)
        check(instance["sha256_at_subscriber"] == result["packet_sha256"], "copias distintas")
        check(
            instance["rows"] == 180 and instance["same_utc_as_previous"] == [32, 63, 94],
            "flujo de TM",
        )
        check(
            instance["state"] == "INITIALIZED" and instance["final_state"] == "OFFLINE",
            "ciclo de instancia",
        )
        for key in ("command_streams", "started_services", "data_links", "processors"):
            check(instance[key] == 0, key)
        (output / "instancia.json").write_text(
            json.dumps(instance, indent=2) + "\n", encoding="utf-8"
        )
        print("Yamcs · instancia inicializada, 180 tuplas verificadas, cierre OFFLINE.", flush=True)
        check(
            before == {p.name: digest(p) for p in mission.iterdir()}, "archivo original modificado"
        )
        subprocess.run(
            [sys.executable, "-B", "-m", "integraciones.zabbix.contraste"],
            cwd=ROOT,
            check=True,
            timeout=40,
        )
        print(json.dumps(result, ensure_ascii=False), flush=True)
        print("Evidencia de Packet Viewer en", output, flush=True)


if __name__ == "__main__":
    main()
