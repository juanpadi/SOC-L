"""Clasificación y clave de documento en el pipeline local posterior al JSON de Wazuh."""

import json
import os
from pathlib import Path

RUTA = "/_ingest/pipeline/socl-wazuh-alerts"
ORIGEN = Path("/usr/share/filebeat/module/wazuh/alerts/ingest/pipeline.json")
MARCA = "socl_clasificacion_v1"
# Una regla de análisis no equivale a un incidente confirmado.
TIPOS = {
    "110711": ("seguridad", "investigar"),
    "110712": ("seguridad", "investigar"),
    "110713": ("infraestructura", "investigar"),
    "110714": ("mision", "revisar"),
    "110715": ("integridad", "investigar"),
    "110716": ("infraestructura", "investigar"),
    "110717": ("mision", "revisar"),
    "110721": ("identidad", "evento"),
    "110722": ("identidad", "evento"),
    "110723": ("identidad", "evento"),
    "110724": ("identidad", "revisar"),
    "110725": ("identidad", "evento"),
}
SCRIPT = """
if (!(ctx.data instanceof Map) || !(ctx.rule instanceof Map)) return;
def id = ctx.rule.id;
if (id == null || !params.tipos.containsKey(id.toString())) return;
def clase = params.tipos[id.toString()];
def d = ctx.data;
boolean identidad = clase[0] == 'identidad';
def canal = identidad ? 'socl.keycloak.v1' : 'socl.wazuh.v1';
if (d.socl_stream != canal) return;
boolean prueba = d.test_id != null;
if (prueba && (!(d.test_id instanceof String) || d.test_id.length() != 32)) return;
def evento = d.event_id;
if (evento == null && prueba && d.seq != null) evento = 'seq-' + d.seq;
if (!(evento instanceof String) || evento.length() == 0 || evento.length() > 120) return;
def lote = prueba ? d.test_id : 'normal';
ctx['_id'] = canal + ':' + id + ':' + lote + ':' + evento;
d.socl_domain = clase[0];
d.socl_triage = clase[1];
if (identidad && id.toString() == '110722' && d.socl_signal == 'IDP_AUTH_BURST') {
    d.socl_triage = 'investigar';
}
if (prueba) d.socl_triage = 'ensayo';
"""


def pipeline(original):
    steps = [s for s in original["processors"] if s.get("script", {}).get("tag") != MARCA]
    if not any("date_index_name" in p for p in steps) or not any("json" in p for p in steps):
        raise ValueError("Se requiere el pipeline JSON diario del laboratorio.")
    steps.append(
        {"script": {"tag": MARCA, "lang": "painless", "source": SCRIPT, "params": {"tipos": TIPOS}}}
    )
    return {**original, "processors": steps}


def verificar(local, cfg):
    """Simular documentos anónimos. No se crea ningún índice ni alerta de misión."""
    inputs = []
    for rule in TIPOS:
        doc = {
            "socl_stream": "socl.keycloak.v1" if TIPOS[rule][0] == "identidad" else "socl.wazuh.v1",
            "event_id": "a" * 32,
        }
        inputs.append((rule, doc))
    inputs.extend(
        [
            ("110722", dict(inputs[8][1], socl_signal="IDP_AUTH_BURST", event_id="b" * 32)),
            ("110722", dict(inputs[8][1], test_id="b" * 32)),
            ("110722", dict(inputs[8][1], test_id="c" * 32)),
            ("110717", {"socl_stream": "socl.wazuh.v1", "test_id": "b" * 32, "seq": "17"}),
            ("110711", {"socl_stream": "otro", "event_id": "d" * 32}),
            inputs[0],
        ]
    )
    docs = []
    for rule, data in inputs:
        msg = {"timestamp": "2026-12-13T03:00:00.000+0000", "rule": {"id": rule}, "data": data}
        docs.append(
            {
                "_index": "socl-simulacion",
                "_source": {
                    "message": json.dumps(msg),
                    "fields": {"index_prefix": "wazuh-alerts-4.x-"},
                },
            }
        )
    result = local("/_ingest/pipeline/_simulate", "POST", {"pipeline": cfg, "docs": docs}, "admin")[
        "docs"
    ]
    ids = [row["doc"].get("_id") for row in result]
    rows = [row["doc"]["_source"]["data"] for row in result]
    if (
        len(ids) != len(docs)
        or len(set(ids[:-2])) != len(docs) - 2
        or ids[0] != ids[-1]
        or not ids[0].startswith("socl.wazuh.v1:110711:normal:")
        or "socl_triage" in rows[-2]
        or [row["socl_triage"] for row in rows[-6:-2]]
        != ["investigar", "ensayo", "ensayo", "ensayo"]
        or [row["socl_triage"] for row in rows[: len(TIPOS)]] != [v[1] for v in TIPOS.values()]
    ):
        raise RuntimeError("No se verificaron las claves y clasificaciones de ensayo.")
    return len(docs)


def activar(local, copia):
    actual = local(RUTA, usuario="admin")["socl-wazuh-alerts"]
    nuevo = pipeline(actual)
    n = verificar(local, nuevo)
    if not copia.exists():
        with copia.open("x", encoding="utf8") as fp:
            os.fchmod(fp.fileno(), 0o600)
            json.dump(actual, fp)
            fp.flush()
            os.fsync(fp.fileno())
    if local(RUTA, "PUT", nuevo, "admin").get("acknowledged") is not True:
        raise RuntimeError("No se confirmó la actualización del pipeline.")
    return n


if __name__ == "__main__":
    import sys

    from control import SECRETO, local

    if os.geteuid() != 0 or Path("/etc/socl/entorno").read_text().strip() != "SOCL-Lab-v1":
        raise SystemExit(2)
    copia = SECRETO / "pipeline-antes-etapa5.json"
    if sys.argv[1:] == ["simular"]:
        print("Simulaciones", verificar(local, pipeline(json.loads(ORIGEN.read_text()))))
    elif sys.argv[1:] == ["activar"]:
        print("Pipeline actualizado. Simulaciones", activar(local, copia))
    elif sys.argv[1:] == ["restaurar"]:
        if (
            local(RUTA, "PUT", json.loads(copia.read_bytes()), "admin").get("acknowledged")
            is not True
        ):
            raise RuntimeError("No se confirmó la restauración del pipeline.")
        print("Se repuso el pipeline anterior.")
    else:
        raise SystemExit(2)
