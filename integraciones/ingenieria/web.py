"""Rutas de consulta bajo la autenticación y la política de origen de la consola."""

import hashlib
import subprocess
import time
from pathlib import Path

from flask import Response, jsonify, request, send_from_directory

from .lector import yamcs
from .perfil import LIMIT, MAX_MS, PARAMETROS, analizar, encode_tm, xmldb

STATIC = Path(__file__).resolve().parent
UI = STATIC.parents[1] / "socl/ui"


def _cursor(run, count, last):
    # Identifica el extremo de una ventana de sólo anexado. No concede acceso.
    return hashlib.sha256(
        f"{run}/{count}/{last['seq']}/{last['wall']}/{last['received']}".encode()
    ).hexdigest()[:32]


def _profile(rows):
    # Geometría calculada en tierra, fuera del contrato binario de los 138 canales.
    return [{k: v for k, v in row.items() if k != "geo"} for row in rows[-LIMIT:]]


def _public(context):
    """Lista cerrada de datos de planificación para el visor de solo lectura."""
    result = {
        k: context[k]
        for k in ("epoch", "previous", "contacts", "eclipses", "projection", "campus")
        if k in context
    }
    result["commands"] = [
        {k: c[k] for k in ("id", "code", "at", "end", "status", "station") if k in c}
        for c in context.get("commands", [])
    ]
    now = context.get("now") or {}
    result["now"] = {
        k: now[k] for k in ("t", "station", "link", "el", "lat", "lon", "sunlit") if k in now
    }
    result["visible"] = any(site["visible"] for site in now.get("sites", []))
    center = context.get("centro") or {}
    if center:
        result["centro"] = {
            "yamcs_url": center.get("yamcs_url"),
            "services": {
                name: {
                    k: item[k]
                    for k in ("available", "connected", "received_at", "last_seq", "archived")
                    if k in item
                }
                for name, item in center.get("services", {}).items()
                if name in ("receiver", "yamcs") and item
            },
        }
    return result


def registrar(app, leer, interval=None):
    """leer devuelve una instantánea coherente de la corrida y sus últimas entregas."""

    @app.get("/mct6")
    def ingenieria_mct():
        return send_from_directory(STATIC, "mct.html")

    @app.get("/api/ingenieria/mct.js")
    def ingenieria_script():
        return send_from_directory(STATIC, "mct.js")

    @app.get("/api/ingenieria/estilo/<name>")
    def ingenieria_estilo(name):
        if name == "mct7.css":
            return send_from_directory(STATIC, name)
        if name in {"mct.css", "plex-sans.woff2"}:
            return send_from_directory(UI, name)
        if name in {"socl.svg", "austral.svg"}:
            if (UI / "brand" / name).is_file():
                return send_from_directory(UI / "brand", name)
            if name == "socl.svg":
                return send_from_directory(UI, name)
            return send_from_directory(UI.parent / "static", "mark.svg")
        return "", 404

    @app.get("/api/ingenieria/xtce")
    def ingenieria_xtce():
        return Response(
            xmldb(),
            mimetype="application/xml",
            headers={"Content-Disposition": 'attachment; filename="austral6.xml"'},
        )

    @app.get("/api/ingenieria/datos")
    def ingenieria_datos():
        item = leer()
        rows = item["rows"][-LIMIT:]
        total = item.get("total", len(item["rows"]))
        start = request.args.get("desde", 0, type=int) - (total - len(rows))
        append = 0 < start <= len(rows) and request.args.get("cursor") == _cursor(
            item["run"], total - len(rows) + start, rows[start - 1]
        )
        cursor = _cursor(item["run"], total, rows[-1]) if rows else ""
        return jsonify(
            run=item["run"],
            now=item["now"],
            host_utc=time.time_ns() // 1_000_000,
            context=_public(item["context"]) if item.get("context") else None,
            history=interval is not None,
            rows=rows[start:] if append else rows,
            total=total,
            cursor=cursor,
            append=append,
            parameters=None if append else PARAMETROS,
        )

    @app.get("/api/ingenieria/intervalo")
    def ingenieria_intervalo():
        if interval is None:
            return jsonify(error="Archivo del turno no disponible."), 404
        start = request.args.get("start", type=int)
        end = request.args.get("end", type=int)
        run = request.args.get("run")
        if not run or start is None or end is None or not 0 < start < end <= MAX_MS:
            return jsonify(error="Indicá ciclo y límites UTC de generación en milisegundos."), 400
        result = interval(start, end)
        if result["run"] != run:
            return jsonify(error="El ciclo cambió. Actualizá la vista."), 409
        return jsonify(
            run=run,
            start=start,
            end=end,
            rows=result["rows"],
            clipped=result["clipped"],
        )

    @app.get("/api/ingenieria/estado")
    def ingenieria_estado():
        item = leer()
        rows = _profile(item["rows"])
        return jsonify(
            run=item["run"],
            now=item["now"],
            total=item.get("total", len(item["rows"])),
            **analizar(rows, now=item["now"]),
        )

    @app.get("/api/ingenieria/binario")
    def ingenieria_binario():
        rows = _profile(leer()["rows"])
        if not rows:
            return jsonify(error="No hay recepciones en esta misión."), 409
        return Response(
            b"".join(map(encode_tm, rows)),
            mimetype="application/octet-stream",
            headers={"Content-Disposition": 'attachment; filename="austral6.bin"'},
        )

    @app.get("/api/ingenieria/yamcs")
    def ingenieria_yamcs():
        if request.method != "GET" or request.headers.get("Sec-Fetch-Site") in {
            "same-site",
            "cross-site",
        }:
            return jsonify(error="Consultá Yamcs desde el centro."), 403
        item = leer()
        rows = _profile(item["rows"])
        if not rows or analizar(rows)["conflicts"]:
            return jsonify(error="Se requiere telemetría sin secuencias en conflicto."), 409
        try:
            result = yamcs(rows, now=item["now"])
        except (ValueError, RuntimeError, OSError, subprocess.SubprocessError):
            return jsonify(
                error="No se pudo validar el lote en Yamcs. Revisá el lector local o reintentá si está ocupado."
            ), 503
        return jsonify(
            run=item["run"], now=item["now"], total=item.get("total", len(item["rows"])), **result
        )
