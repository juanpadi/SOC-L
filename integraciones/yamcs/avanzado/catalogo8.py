"""Aceptación integrada de TC e identidad sobre copias aisladas de laboratorio."""

import argparse
import json
import os
import queue
import secrets
import socket
import subprocess
import threading
import time
from contextlib import closing
from copy import deepcopy
from pathlib import Path
from unittest.mock import patch

from integraciones.continuidad import paquete
from integraciones.continuidad.custodia import private
from integraciones.identidad import admin
from integraciones.tierra.recepcion import estacion
from scripts import aceptacion7 as base
from scripts.requisitos import checked_node
from socl.avanzado.acceso import Access
from socl.avanzado.archivo import check, secure
from socl.avanzado.diccionario import COMANDOS
from socl.centro.__main__ import connected

from . import Centro
from .instancia import BASE, ROOT

YAMCS = ("127.0.0.9", 18090)
PUESTO = ("127.0.0.10", 8766)
IDP = ("127.0.0.5", 18082)
OP, DIR, TEACHER, OBSERVER, ANALYST = range(5)


class Browser:
    def __init__(self, names, folder):
        env = {
            k: os.environ[k] for k in ("SystemRoot", "WINDIR", "PATH", "COMSPEC") if k in os.environ
        }
        env.update(
            {
                k: str(folder)
                for k in ("TEMP", "TMP", "TMPDIR", "HOME", "USERPROFILE", "APPDATA", "LOCALAPPDATA")
            }
        )
        env.update(
            PLAYWRIGHT_BROWSERS_PATH=str(ROOT / ".local/browsers"), NODE_DISABLE_COMPILE_CACHE="1"
        )
        self.child = subprocess.Popen(
            [checked_node(), Path(__file__).with_suffix(".cjs"), *names],
            cwd=ROOT,
            env=env,
            creationflags=subprocess.CREATE_NO_WINDOW,
            stdin=subprocess.PIPE,
            stdout=subprocess.PIPE,
            text=True,
            encoding="utf-8",
            bufsize=1,
        )
        self.lines = queue.Queue()

        def read():
            for line in self.child.stdout:
                self.lines.put(line)
            self.lines.put(None)

        self.thread = threading.Thread(target=read, daemon=True)
        self.thread.start()

    def call(self, op, user=OP, **payload):
        self.child.stdin.write(json.dumps(dict(op=op, user=user, **payload)) + "\n")
        self.child.stdin.flush()
        line = self.lines.get(timeout=95)
        check(line, "Navegador interrumpido.")
        result = json.loads(line)
        if "error" in result:
            raise ValueError(f"Error de navegador en {op}/{user} {result['error']} {result['at']}")
        return result

    def action(self, action, user=OP, status=200, **body):
        response = self.call("action", user, body=dict(action=action, **body))
        check(response["status"] == status, f"{action} devolvió HTTP {response['status']}")

    def tc(self, code, args, user=OP, status=200, renew=True):
        res = self.call("tc", user, code=code, args=args, renew=renew)
        check(res["status"] == status, f"{code} devolvió HTTP {res['status']} en vez de {status}.")
        if status == 200:
            expected = "revision_independiente" if COMANDOS[code]["critical"] else "solicitudes"
            check(
                res["queue"] == expected and res["command"] == "/Austral6/" + code,
                "Cola incorrecta.",
            )

    def close(self):
        self.child.stdin.close()
        try:
            self.child.wait(12)
        except subprocess.TimeoutExpired:
            self.child.terminate()
            self.child.wait(8)
        self.thread.join(4)
        self.child.stdout.close()


def wait(probe, description, timeout=30):
    limit = time.monotonic() + timeout
    while time.monotonic() < limit:
        result = probe()
        if result:
            return result
        time.sleep(0.18)
    raise TimeoutError(description)


def report(section, value):
    print(section, json.dumps(value, ensure_ascii=False), flush=True)


def open_sessions(b):
    # La cuenta de análisis ya posee un grupo del turno, pero aún no ha abierto el puesto.
    raw = b.call("direct", ANALYST)
    check(raw["yamcs"] == raw["archive"] == 401, "Yamcs aceptó lectura sin concesión de Meridiano.")
    report("Sin sesión en puesto", raw)
    for i in (OP, DIR, TEACHER, OBSERVER):
        result = b.call("login", i)
        report("Sesión " + str(i), result)
        check(
            set(result["roles"]) == ({"Lector", "Emisor"} if i == OP else {"Lector"}),
            "Roles de Yamcs.",
        )
        check(all(v == 200 for v in result["access"].values()), "Falta acceso a una herramienta.")
        if i != OP:
            b.tc("SYS_QUERY", {}, i, status=403)
    b.call("freeze", OBSERVER)
    return time.monotonic()


def native(b, ctrl, code, args, seconds=5, *, expected="VERIFICADO", expire=False):
    def order():
        with ctrl.lock:
            entered = ctrl.store.state["commands"]
            return deepcopy(entered[-1]) if len(entered) > before else None

    with ctrl.lock:
        before = len(ctrl.store.state["commands"])
    b.tc(code, args)
    item = wait(order, "Orden ausente " + code)
    check(
        item["source"] == "Yamcs" and item["args"] == args and item["code"] == code,
        "Orden distinta.",
    )
    if item["critical"]:
        check(item["status"] == "SOLICITADO", "Falta segunda firma.")
        if not expire:
            b.action("release", status=409, id=item["id"])
            b.action("approve", status=403, id=item["id"], reason="Sin atribución.")
            b.action("approve", DIR, id=item["id"], reason="Verificación independiente del ensayo.")
            b.action("release", id=item["id"])
    b.action("step", seconds=seconds)
    final = order()
    report(code, [final["id"], final["status"], final.get("sample_after")])
    check(final["status"] == expected, "Resultado inesperado para " + code)
    if expected == "VERIFICADO":
        phases = [e["status"] for e in final["history"]]
        check(
            phases[-5:] == ["TRANSMITIDO", "RECIBIDO", "ACEPTADO", "EJECUTADO", "VERIFICADO"],
            "Fases incompletas.",
        )
        check(final["sample_after"] > final["sample_before"], "No hay muestra posterior.")
        if final["critical"]:
            check(
                final["requested"] != final["approved"] != final["released"],
                "Aprobación no independiente.",
            )
    return final


def catalog(b, ctrl, y):
    b.action("inject", TEACHER, fault="PROCESS_HANG", at=5)
    b.action("step", seconds=5)
    cases = [
        ("OBC_RESTART", {"process": "PAYLOAD"}),
        ("FDIR_ACK", {"alarm": "OBC_PROCESS"}),
        ("SYS_QUERY", {}),
        ("EPS_CHANNEL", {"channel": "AUX", "enabled": False}),
        ("TCS_SELECT", {"sensor": "B"}),
        ("TCS_HEATER", {"heater": "BAT", "mode": "OFF"}),
        ("TCS_ISOLATE", {"heater": "CAM"}),
        ("COMMS_SELECT", {"chain": "RX", "side": "B"}),
        ("ADCS_WHEEL", {"wheel": "R"}),
        ("ADCS_MODE", {"mode": "NADIR"}),
        ("PAY_ACQUIRE", {"id": "PAUSA", "priority": 1}),
        ("PAY_STOP", {}),
        ("PAY_ACQUIRE", {"id": "ENSAYO", "priority": 2}, 35),
        ("PAY_DOWNLINK", {"id": "ENSAYO"}, 25),
        ("PAY_DELETE", {"id": "ENSAYO"}),
        ("OBC_REBOOT", {}, 50),
        ("SYS_MODE", {"mode": "NOMINAL"}),
    ]
    check({c[0] for c in cases} == COMANDOS.keys(), "Catálogo de ensayo incompleto.")
    orders = [native(b, ctrl, *case) for case in cases]
    # Reentregar la misma petición firmada ya tramitada. Un nuevo envío HTTP
    # genera otro CommandId y representa una intención distinta.
    with ctrl.network.dispatch:
        rev = ctrl.store.revision
        ctrl.network._request(ctrl, y._read("pedidos/" + orders[2]["native"] + ".json"))
        check(ctrl.store.revision == rev, "Se repitió una solicitud ya atendida.")
    native(b, ctrl, "PAY_STOP", {}, expected="RECHAZADO")
    native(b, ctrl, "SYS_MODE", {"mode": "SAFE"}, expected="TIEMPO AGOTADO", expire=True)
    # Un argumento sobrante es inválido incluso en los tres TC sin argumentos.
    invalid = [
        ("SYS_MODE", {"mode": "INEXISTENTE"}),
        ("PAY_ACQUIRE", {"id": "ENSAYO", "priority": 0}),
        ("PAY_ACQUIRE", {"id": "ENSAYO", "priority": 1.25}),
        ("PAY_ACQUIRE", {"id": "ENSAYO", "priority": "01"}),
        ("PAY_DELETE", {"id": "inválido"}),
        ("EPS_CHANNEL", {"channel": "AUX", "enabled": "false"}),
    ]
    for code, params in {c[0]: c[1] for c in cases}.items():
        invalid.append((code, {**params, "ajeno": 1}))
        for name in params:
            invalid.append((code, {k: v for k, v in params.items() if k != name}))
    for code, params in invalid:
        b.tc(code, params, status=400)
    report("Argumentos rechazados HTTP 400", len(invalid))
    wait(lambda: ctrl.network.cursor == ctrl.store.total, "Distribución incompleta.")

    def history():
        items = y.api("/api/archive/austral/commands?limit=100")["commands"]
        rows = [{a["name"]: a["value"].get("stringValue") for a in cmd["attr"]} for cmd in items]
        return (
            rows if len(rows) == 19 and all("CommandComplete_Status" in r for r in rows) else None
        )

    rows = wait(history, "Historial nativo incompleto.")
    ok = {
        r["SolicitudSOCL"]
        for r in rows
        if r["CommandComplete_Status"] == "OK"
        and r.get("Verifier_Verificado_Status") == "OK"
        and r["EjercicioSOCL"] == ctrl.store.run
    }
    check({o["native"] for o in orders} == ok, "Falta correlacionar mandos verificados.")
    check(sum(r["CommandComplete_Status"] == "NOK" for r in rows) == 2, "Faltan cierres negativos.")
    return dict(
        codes=len(COMANDOS),
        verified=len(ok),
        rejected=1,
        expired=1,
        invalid=len(invalid),
        duplicates=0,
        independent=sum(o["critical"] for o in orders),
    )


def pending_expiry(b, ctrl, y):
    with ctrl.network.dispatch:
        before = ctrl.store.revision
        b.tc("SYS_QUERY", {})
        request = wait(y.solicitudes, "Falta petición pendiente.")[0]
        time.sleep(31)
    reply = wait(lambda: y.ultimo(request["id"]), "Sin rechazo por antigüedad.")
    check(
        reply["final"] and not reply["ok"] and ctrl.store.revision == before,
        "Se autorizó fuera de plazo.",
    )
    return dict(expired=reply["estado"], limit_seconds=30)


def check_identity(b, access, names):
    check(
        admin.HOST == IDP[0] and all(n.startswith("ensayo-6") for n in names),
        "Proveedor o nombres ajenos.",
    )
    ids = [admin.find(n)["id"] for n in names]

    def path(i):
        return "/users/" + ids[i]

    def revoke(i):
        admin.request("POST", path(i) + "/logout")
        check(
            not admin.request("GET", path(i) + "/sessions"), "Sesión persistente en el proveedor."
        )
        return b.call("state", i)

    result = {}
    for i in (OP, DIR, TEACHER):
        b.call("freeze", i)
        check(all(v == 200 for v in b.call("state", i).values()), "Sesión inicial ausente.")

    access.assign(ids[OP], ["engineer"])
    result["change"] = b.call("state", OP)
    check(
        result["change"]["puesto"] == 200 and result["change"]["after"] == 401,
        "Rol anterior vigente.",
    )
    b.tc("SYS_QUERY", {}, status=401, renew=False)
    report("Retiro de rol", result["change"])

    admin.request("PUT", path(TEACHER), dict(enabled=False))
    result["disable"] = b.call("state", TEACHER)
    result["disabled_logout"] = revoke(TEACHER)
    check(all(v == 401 for v in result["disabled_logout"].values()), "Sesión no revocada.")

    groups = admin.request("GET", path(DIR) + "/groups")
    check(len(groups) == 1 and groups[0]["path"] == "/socl-turno", "Grupo de prueba incorrecto.")
    admin.request("DELETE", path(DIR) + "/groups/" + groups[0]["id"])
    result["group"] = b.call("state", DIR)
    result["group_logout"] = revoke(DIR)
    check(all(v == 401 for v in result["group_logout"].values()), "Grupo retirado aún autorizado.")

    result["logout"] = revoke(OP)
    check(all(v == 401 for v in result["logout"].values()), "Revocación incompleta.")
    access.assign(ids[OP], ["controller", "engineer", "station", "planner"])
    result["restored"] = b.call("login", OP)
    check("Emisor" in result["restored"]["roles"], "No se pudo recuperar el perfil.")
    return result


def run(only_identity=False):
    check((base.HOST, base.PORT) == PUESTO and base.base.COPY == IDP[0], "Orígenes incompatibles.")
    for addr in [PUESTO, YAMCS, IDP, (IDP[0], 19082)]:
        with socket.socket() as s:
            s.bind(addr)
    started = time.monotonic()
    result = {}
    folder = private(BASE / "aceptacion-catalogo" / secrets.token_hex(8))
    report("Ejecución", folder.name)
    with paquete.temp() as work:
        restored = work / "copia"
        paquete.open_backup(paquete.named("copias", "cierre-01"), restored)
        with (
            base.isolated(restored),
            patch.object(base.base, "DESTINATIONS", {PUESTO, YAMCS, IDP, (IDP[0], 19082)}),
        ):
            check(admin.HOST == IDP[0], "Proveedor incorrecto.")
            access = Access(work / "turno")
            access.configure()
            y = Centro(validation=True)
            y.home = BASE / "catalogo-yamcs"
            y.configurar()
            report("Proveedor y cliente", True)
            with (
                estacion(copia="cierre-01", atendida=False) as ground,
                base.base._accounts(access) as names,
            ):
                with (
                    connected(access, ground, y, validation=True) as ctrl,
                    base.serve(ctrl, access),
                ):
                    result["run"] = ctrl.store.run
                    report("Ejercicio", ctrl.store.run)
                    with closing(Browser(names, private(work / "browser"))) as b:
                        start = open_sessions(b)
                        if not only_identity:
                            result["catalog"] = catalog(b, ctrl, y)
                            report("Catálogo", result["catalog"])
                        result["identity"] = check_identity(b, access, names)
                        if not only_identity:
                            result["late_request"] = pending_expiry(b, ctrl, y)
                            report("Vencimiento", result["late_request"])
                        time.sleep(max(0, start + 63 - time.monotonic()))
                        idle = b.call("state", OBSERVER)
                        check(
                            idle["yamcs"] == idle["archive"] == 401, "Se aceptó un token vencido."
                        )
                        result["identity"]["idle"] = idle
                        report("Identidad", result["identity"])
                    ctrl.store.verify()
                    result["packets"] = y.estado()["packets"]
                    check(result["packets"] == ctrl.store.total, "Cierre sin conciliación.")
            check(
                not any(admin.find(n) or admin._test_path(n).exists() for n in names),
                "Restos de cuentas de prueba.",
            )
    result["seconds"] = round(time.monotonic() - started, 2)
    with secure(folder / "resultado.json").open("x", encoding="utf-8") as out:
        json.dump(result, out, indent=2)
    report("Cierre", [result["packets"], result["seconds"]])


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--solo-identidad", action="store_true")
    run(parser.parse_args().solo_identidad)
