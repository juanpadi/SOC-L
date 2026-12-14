"""Captura la práctica nominal en una sesión Essential temporal, sin abrir el escritorio."""

import json
import os
import secrets
import subprocess
import tempfile
from contextlib import closing
from pathlib import Path
from threading import Thread
from unittest.mock import patch

from werkzeug.serving import make_server

from integraciones.continuidad.custodia import private
from scripts.requisitos import checked_node
from socl.avanzado.archivo import ROOT
from socl.avanzado.web import create
from socl.campus import sesion
from socl.campus.portal import Portal
from socl.campus.practica import Basic
from socl.campus.programas import choose
from socl.ubicacion import en_unidad_local


def demonstrate(ctrl):
    ctrl.prepare(choose("Essential", "NOM", "Guiada", 0, 0))

    def act(action, **kwargs):
        ctrl.execute(
            "participante",
            ["controller", "planner"],
            ctrl.store.revision,
            dict(action=action, **kwargs),
        )

    act(
        "plan",
        items=[
            dict(code="PAY_ACQUIRE", args=dict(id="DEMO", priority=2), at=5),
            dict(code="PAY_DOWNLINK", args=dict(id="DEMO"), station="COR", at=45),
        ],
    )
    for c in ctrl.store.state["commands"]:
        act("release", id=c["id"])
    act("step", seconds=75)
    product = ctrl.store.state["products"][0]
    if product["status"] != "DELIVERED":
        raise RuntimeError("Se interrumpe la captura sin entrega verificada.")
    act(
        "record",
        field="Evidencia",
        owner="controller",
        text="Producto DEMO entregado. Comprobar el espacio libre y comparar la huella del archivo.",
    )


def capture(folder, dest):
    sid = secrets.token_hex(16)
    profile = "Essential"
    access = sesion.Local(folder / "cliente", sid)
    portal = Portal(profile)
    portal.host = "127.0.0.23"
    with closing(Basic(folder / "libro")) as ctrl:
        demonstrate(ctrl)
        app = create(ctrl, access, campus=portal)
        with make_server(portal.host, 0, app, threaded=True) as server:
            port = server.server_port
            with patch.dict(sesion.ADDRESS, {profile: (portal.host, port)}):
                portal.port = port
                portal.origin = sesion.origin(profile)
                thread = Thread(target=server.serve_forever, daemon=True)
                thread.start()
                try:
                    entry = sesion.grant(dict(state="listo", profile=profile, sid=sid))
                    result = subprocess.run(
                        [checked_node(), str(Path(__file__).with_suffix(".cjs"))],
                        input=json.dumps(dict(entry=entry, dest=str(dest))).encode(),
                        cwd=ROOT,
                        timeout=160,
                        check=False,
                    )
                    if result.returncode:
                        raise RuntimeError("Capturas incompletas.")
                finally:
                    server.shutdown()
                    thread.join(10)


def main():
    base = ROOT / ".local"
    if not en_unidad_local(base) or base.resolve() != base:
        raise RuntimeError("Se requiere la instalación del laboratorio en la unidad del proyecto.")
    dest = private(base / "etapa8" / ("academia-" + secrets.token_hex(6)))
    tmp = base / "tmp"
    tmp.mkdir(exist_ok=True)
    if tmp.resolve() != tmp:
        raise RuntimeError("Directorio temporal inválido.")
    with tempfile.TemporaryDirectory(dir=tmp) as td:
        folder = private(Path(td))
        env = {
            "TEMP": td,
            "TMP": td,
            "TMPDIR": td,
            "PLAYWRIGHT_BROWSERS_PATH": str(base / "browsers"),
            "HOME": td,
            "USERPROFILE": td,
            "APPDATA": td,
            "LOCALAPPDATA": td,
        }
        with patch.dict(os.environ, env), patch.object(sesion, "BASE", folder):
            capture(folder, dest)
    print(dest.relative_to(ROOT))


if __name__ == "__main__":
    main()
