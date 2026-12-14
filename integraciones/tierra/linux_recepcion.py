"""Recepción de tramas en la red de la copia. Este módulo se ejecuta sólo como PID 1."""

import base64
import hashlib
import http.client
import json
import os
import secrets
import shutil
import socket
import struct
import sys
import threading
import time
from collections import deque
from pathlib import Path

import aula_privada as a
import continuidad_privada as iso

a.NGINX = a.NGINX.replace(
    'location / { default_type text/plain; return 200 "SOCL-AULA"; }',
    """
    client_max_body_size 2048;
    proxy_connect_timeout 1s;
    proxy_read_timeout 1s;
    proxy_send_timeout 1s;
    proxy_next_upstream off;
    proxy_buffering off;
    location = /tm { proxy_pass http://127.0.0.1:18121; }
    location = /ready { proxy_pass http://127.0.0.1:18121; }
    location / { return 404; }
    """,
)

RECEIVER = """
from http.server import HTTPServer,BaseHTTPRequestHandler
import hashlib
class Receiver(BaseHTTPRequestHandler):
    timeout=2
    def log_message(self, *args):
        pass
    def binary(self,payload):
        self.send_response(200)
        self.send_header('Content-Type','application/octet-stream')
        self.send_header('Content-Length',str(len(payload)))
        self.send_header('Cache-Control','no-store')
        self.send_header('X-SOCL-Digest',hashlib.sha256(payload).hexdigest())
        self.end_headers()
        self.wfile.write(payload)
    def do_GET(self):
        if self.path!='/ready':
            return self.send_error(404)
        self.binary(b'SOCL-AULA')
    def do_POST(self):
        size=int(self.headers.get('Content-Length','0'))
        if self.path!='/tm' or size<1 or size>2048:
            return self.send_error(400)
        payload=self.rfile.read(size)
        if len(payload)!=size:
            return self.send_error(400)
        self.binary(payload)
HTTPServer(('127.0.0.1',18121),Receiver).serve_forever()
"""

RULES = {
    "CAIDA": ("110741", 6, "disponibilidad"),
    "RESTABLECIDO": ("110742", 3, "disponibilidad"),
    "AISLAR": ("110743", 5, "administracion"),
    "CUARENTENA": ("110744", 5, "administracion"),
    "RECONECTAR": ("110745", 3, "administracion"),
    "RECUPERAR": ("110746", 3, "administracion"),
    "SESION_REVOCADA": ("110747", 4, "identidad"),
    "CUENTA_ACTUALIZADA": ("110748", 5, "identidad"),
    "CAMBIO_PRIVILEGIOS": ("110749", 7, "seguridad"),
    "CONFIGURACION": ("110750", 8, "seguridad"),
    "LOGIN_ERROR": ("110751", 5, "identidad"),
    "DIRECTORIO": ("110752", 5, "identidad"),
}
a.RULES7 = (
    """
<group name="socl_tierra,">
  <rule id="110740" level="0">
    <decoded_as>json</decoded_as>
    <field name="socl_stream" type="pcre2">^socl[.]ground[.]v7$</field>
    <description>SOCL | Estación receptora</description>
  </rule>
"""
    + "".join(
        f"""<rule id="{number}" level="{level}">
    <if_sid>110740</if_sid><field name="accion" type="pcre2">^{event}$</field>
    <description>SOCL | {domain} | {event}</description><group>socl_{domain},</group>
    </rule>
"""
        for event, (number, level, domain) in RULES.items()
    )
    + "</group>\n"
)

METRICS = {
    "enlace": "Enlace interno",
    "proceso": "Proceso nginx",
    "receptor": "Receptor de tramas",
    "agente": "Agente Wazuh",
    "contacto": "Contacto previsto",
    "disponible": "Estación disponible",
    "edad": "Edad TM en segundos de misión",
    "edad_valida": "Hay referencia de edad TM",
    "errores": "Errores de procesamiento",
    "recibidos": "Paquetes transportados",
    "perdidos": "Entregas fallidas",
    "cordoba": "Estación Córdoba",
    "ushuaia": "Estación Ushuaia",
    "canarias": "Estación Canarias",
    "pss": "Memoria proporcional del aula (KiB)",
    "libres": "Espacio libre Linux (MiB)",
    "configuracion": "Configuración íntegra",
}
HOST = "SOCL-Aula"
if getattr(a, "PROFESIONAL", False) and getattr(a, "CYBER", False):
    METRICS.update(
        ldaps="LDAPS · última prueba de disponibilidad",
        lectura="Directorio · pertenencia de consulta",
        autenticaciones="Directorio · autenticaciones",
        cambios="Directorio · operaciones administrativas",
        fallidos="Directorio · fallos de ingreso",
    )
DASH = "Ground Segment Operations · SOCL"
ENTRY = Path("/var/lib/socl/entrada/aula.jsonl")


def send(values):
    data = [
        dict(host=HOST, key="aula." + key, value=str(int(number)))
        for key, number in values.items()
        if key in METRICS and type(number) in (bool, int) and 0 <= number < 2**63
    ]
    raw = json.dumps({"request": "sender data", "data": data}).encode()
    with socket.create_connection(("127.0.0.1", 10051), timeout=2) as conn:
        conn.sendall(struct.pack("<5sQ", b"ZBXD\x01", len(raw)) + raw)
        with conn.makefile("rb") as response:
            header, size = struct.unpack("<5sQ", response.read(13))
            iso.require(header == b"ZBXD\x01" and 0 < size < 65536)
            answer = json.loads(response.read(size))
            return answer.get("response") == "success" and answer["info"].startswith(
                f"processed: {len(data)}; failed: 0;"
            )


def relay(raw):
    body = base64.b64decode(raw, validate=True)
    iso.require(1 <= len(body) <= 2048)
    conn = http.client.HTTPConnection(a.IP, a.PORT, timeout=1.5)
    try:
        conn.request("POST", "/tm", body, {"Content-Type": "application/octet-stream"})
        response = conn.getresponse()
        received = response.read(2049)
        if (
            response.status == 200
            and received == body
            and response.getheader("X-SOCL-Digest") == hashlib.sha256(received).hexdigest()
        ):
            return {"payload": base64.b64encode(received).decode("ascii")}
    except (OSError, http.client.HTTPException):
        pass
    finally:
        conn.close()
    return {"payload": None}


def resources():
    pss = 0
    for path in Path("/proc").glob("[0-9]*/smaps_rollup"):
        try:
            pss += sum(
                int(line.split()[1])
                for line in path.read_text().splitlines()
                if line.startswith("Pss:")
            )
        except OSError:
            pass
    return dict(pss=pss, libres=shutil.disk_usage("/").free // (1 << 20))


def configure(lab):
    a.stage("metricas_tierra")
    with lab.config.session() as api:
        ids = api(
            "item.create",
            _ids=[
                dict(
                    hostid=lab.hid,
                    key_="aula." + key,
                    type=2,
                    value_type=3,
                    name=name,
                    history="1d",
                    trends="0",
                    trapper_hosts="127.0.0.1",
                )
                for key, name in METRICS.items()
            ],
        )["itemids"]
        lab.metrics = dict(zip(METRICS, ids, strict=True))
        a.stage("dependencias_tierra")

        def trigger(name, expression, deps=()):
            return api(
                "trigger.create",
                description="Tierra · " + name,
                expression=expression,
                priority=3,
                dependencies=[{"triggerid": k} for k in deps],
            )["triggerids"][0]

        lost = trigger("sin observaciones de red", "nodata(/SOCL-Aula/aula.enlace,60s)=1")
        link = trigger("enlace interno interrumpido", "last(/SOCL-Aula/aula.enlace)=0", [lost])
        silence = api(
            "trigger.get", hostids=[lab.hid], filter={"description": "Aula · sin datos de la sonda"}
        )[0]["triggerid"]
        api(
            "trigger.update",
            triggerid=lab.tid,
            dependencies=[{"triggerid": silence}, {"triggerid": link}],
        )
        station = trigger(
            "estación indisponible en contacto",
            "last(/SOCL-Aula/aula.contacto)=1 and last(/SOCL-Aula/aula.disponible)=0",
            [lost],
        )
        trigger(
            "edad de TM en contacto superior a 30 s de misión",
            "last(/SOCL-Aula/aula.contacto)=1 and last(/SOCL-Aula/aula.edad_valida)=1 and min(/SOCL-Aula/aula.edad,#3)>30",
            [lab.tid, station],
        )
        trigger("error nuevo de procesamiento", "change(/SOCL-Aula/aula.errores)>0", [lab.tid])
        trigger(
            "configuración de recepción alterada", "last(/SOCL-Aula/aula.configuracion)=0", [lost]
        )
        if "ldaps" in METRICS:
            trigger(
                "LDAPS sin respuesta",
                "last(/SOCL-Aula/aula.ldaps)=0 and nodata(/SOCL-Aula/aula.ldaps,60s)=0",
            )
        a.stage("panel_tierra")
        cells = [("Disponibilidad", lab.iid), ("Tiempo TCP", lab.latency)]
        cells.extend((METRICS[k], v) for k, v in lab.metrics.items())
        widgets = [
            dict(
                type="item",
                name=title,
                x=18 * (i % 4),
                y=3 * (i // 4),
                width=18,
                height=3,
                fields=[{"type": 4, "name": "itemid.0", "value": item}],
            )
            for i, (title, item) in enumerate(cells)
        ]
        lab.panel = api(
            "dashboard.create",
            name=DASH,
            private=0,
            pages=[dict(name="Recepción", widgets=widgets)],
        )["dashboardids"][0]
    a.stage("lectura_panel_tierra")
    with lab.config.session(viewer=True) as api:
        dashboard = api("dashboard.get", dashboardids=[lab.panel], selectPages="extend")[0]
        iso.require(
            dashboard["name"] == DASH and len(dashboard["pages"][0]["widgets"]) == len(widgets)
        )


class Ground(a.Aula):
    def __init__(self):
        self.worker = None
        self.metrics = {}
        self.inputs = {}
        self.snapshot = {}
        self.pending = deque(maxlen=48)
        self.events = deque(maxlen=24)
        self.before = True
        self.config_ok = True
        self.pro = None
        self.startup = sys.modules.get("linux_arranque")
        if self.startup:
            iso.require(a.PROFESIONAL and not a.CYBER)
            self.startup.iniciar(iso, super().__init__)
            self.start_times["extraccion_s"] = iso.extraccion_s
        else:
            super().__init__()
        if not self.metrics:
            self.configure_metrics()
        if getattr(a, "PROFESIONAL", False) and self.pro is None:
            import nativa

            self.pro = nativa.Nativa(self)
        self.first = threading.Event() if self.startup else None
        threading.Thread(target=self.watch, daemon=True).start()
        if self.first:
            # Evita un sondeo en vacío. El cliente sigue comprobando servicio,
            # edad, valor, incidencia y enlace antes de admitir el turno.
            self.first.wait(0.35)
        a.emit(**self.info, dashboard=DASH, widgets=len(METRICS) + 2, nativa=bool(self.pro))

    def configure_probe(self):
        super().configure_probe()
        if getattr(a, "PROFESIONAL", False):
            # La primera observación ya se puede enviar durante el alta de
            # los servicios restantes. Se sigue exigiendo la muestra en la API.
            send({"enlace": self.inspect()["link"]})

    def confirm_probe(self):
        if self.startup:
            import nativa

            self.startup.confirmar(self, nativa.Nativa, send)
        else:
            super().confirm_probe()

    def configure_metrics(self):
        configure(self)

    def start_service(self):
        if self.worker is None or self.worker.poll() is not None:
            self.worker = iso.start(
                *self.inner,
                "chroot",
                "--userspec=www-data:www-data",
                str(a.END),
                "/usr/bin/python3",
                "-IBu",
                "-c",
                RECEIVER,
            )
        super().start_service()

    def notice(self, event, operation=None):
        if not getattr(a, "CYBER", True):
            return
        if event not in RULES:
            raise ValueError("evento")
        ident = secrets.token_hex(16)
        row = dict(socl_stream="socl.ground.v7", accion=event, event_id=ident)
        if operation is not None:
            row["operacion"] = operation
        with ENTRY.open("ab") as stream:
            stream.write((json.dumps(row) + "\n").encode())
        self.pending.append((event, ident, operation))

    def dashboard(self, api):
        all_items = api(
            "item.get",
            hostids=[self.hid],
            output=["itemid", "key_", "lastclock", "lastvalue", "state"],
        )
        live = {item["itemid"]: item for item in all_items}
        signals = api(
            "trigger.get",
            hostids=[self.hid],
            output=["triggerid", "description", "lastchange", "value", "state"],
        )
        trigger = next(row for row in signals if row["triggerid"] == self.tid)
        service = live[self.iid]
        lag = int(time.time()) - int(service["lastclock"])
        metric = live[self.latency]
        latency = float(metric["lastvalue"] or 0)
        return {
            "value": int(service["lastvalue"] or 0),
            "measured": int(service["lastclock"]),
            "problem": trigger["value"] == "1",
            "problemas": [
                item["description"]
                for item in signals
                if item["value"] == "1" and item["state"] == "0"
            ],
            "changed": int(trigger["lastchange"]),
            "age_s": lag,
            "valid": service["state"] == trigger["state"] == "0" and -2 <= lag <= 10,
            "duration_ms": round(1000 * latency, 3)
            if metric["state"] == "0"
            and latency > 0
            and -2 <= time.time() - int(metric["lastclock"]) <= 10
            else None,
            "dashboard": DASH,
            "widgets": len(METRICS) + 2,
            "metricas": {
                key: int(live[item]["lastvalue"])
                for key, item in self.metrics.items()
                if live[item]["state"] == "0"
                and live[item]["lastvalue"]
                and -2 <= time.time() - int(live[item]["lastclock"]) <= 10
            },
        }

    def alerts(self):
        if not getattr(a, "CYBER", True):
            return []
        for _ in range(len(self.pending)):
            event, ident, operation = self.pending.popleft()
            number, _, domain = RULES[event]
            match = a.alert(number, ident)
            if match and (not operation or match.get("operacion") == operation):
                self.events.append(
                    dict(
                        rule=number,
                        action=event,
                        domain=domain,
                        level=match["level"],
                        timestamp=match["timestamp"],
                        **({"operacion": operation} if operation else {}),
                    )
                )
            else:
                self.pending.append((event, ident, operation))
        found = super().command("wazuh", {})["alerts"]
        for row in found:
            if row["rule"] in ("554", "553"):
                row["domain"] = "integridad"
                row["action"] = "ALTA DE ARCHIVO" if row["rule"] == "554" else "RETIRO DE ARCHIVO"
            else:
                row["domain"] = "identidad"
        return sorted([*self.events, *found], key=lambda row: row["timestamp"])

    def watch(self):
        while True:
            try:
                with self.config.session(viewer=True) as viewer:
                    while True:
                        status = self.inspect()
                        enabled = status["http"]
                        if enabled != self.before:
                            self.notice("RESTABLECIDO" if enabled else "CAIDA")
                            self.before = enabled
                        ok = (a.END / "etc/estacion.conf").read_text() == a.NGINX
                        if self.config_ok and not ok:
                            self.notice("CONFIGURACION")
                        self.config_ok = ok
                        agent = (
                            getattr(a, "CYBER", True)
                            and status["link"]
                            and all(p.poll() is None for p in self.clients)
                            and b"terminal-aula" in iso.run("/var/ossec/bin/agent_control", "-lc")
                        )
                        current = resources()
                        current.update(
                            enlace=status["link"],
                            proceso=status["process"],
                            agente=agent,
                            receptor=self.worker.poll() is None,
                            configuracion=ok,
                        )
                        sent = send({**self.inputs, **current})
                        health = self.dashboard(viewer)
                        self.snapshot = dict(
                            servicio=enabled,
                            enlace=status["link"],
                            proceso=status["process"],
                            recursos=current,
                            zabbix={**health, "envio": sent},
                            wazuh={"alerts": self.alerts(), "agente": agent},
                            sonda=int(time.time() * 1000),
                        )
                        if self.first:
                            self.first.set()
                        time.sleep(1.25)
            except Exception as err:
                self.snapshot = {**self.snapshot, "diagnostico": type(err).__name__}
                time.sleep(2)

    def command(self, action, data):
        if action == "directorio":
            iso.require(self.pro and a.CYBER)
            row = data["event"]
            keys = {"ldaps", "lectura", "autenticaciones", "cambios", "fallidos"}
            iso.require(type(row) is dict and row.keys() == keys | {"operacion"})
            operation = row["operacion"]
            iso.require(type(row["lectura"]) is bool and type(row["ldaps"]) is bool)
            iso.require(
                all(
                    type(row[k]) is int and 0 <= row[k] < 2**63
                    for k in ("autenticaciones", "cambios", "fallidos")
                )
            )
            notice = operation in (
                "rescate",
                "ingresar",
                "revocar",
                "deshabilitar",
                "habilitar",
                "retirar",
                "asignar",
                "interrumpir",
                "recuperar",
                "restaurar",
            )
            iso.require(
                notice
                or operation
                in ("estado", "usuarios", "grupos", "politica", "auditoria", "sesion", "acceso")
            )
            iso.require(send({k: row[k] for k in keys}))
            if notice:
                self.notice("DIRECTORIO", operation)
            return dict(emitido=notice, ldaps=row["ldaps"])
        if action.startswith("pro-") and self.pro:
            return self.pro.command(action, data)
        if action == "trama":
            return relay(data["payload"])
        if action == "sondeo":
            self.inputs = data["metrics"]
            return self.snapshot
        if action == "recursos":
            return resources()
        if action == "configuracion":
            file = a.END / "etc/estacion.conf"
            return {
                "integra": file.read_text() == a.NGINX,
                "sha256": hashlib.sha256(file.read_bytes()).hexdigest(),
                "nginx": a.NGINX.strip().splitlines(),
            }
        if action == "aviso":
            self.notice(data["event"])
            return {"ok": True}
        if action == "wazuh":
            return self.snapshot.get("wazuh", {"alerts": []})
        if action == "zabbix":
            return self.snapshot.get("zabbix", {"valid": False})
        result = super().command(action, data)
        if action in {"aislar", "cuarentena", "reconectar", "recuperar"}:
            self.notice(action.upper())
        return result


def main():
    lab = Ground()
    while True:
        maximum = 1048576 if lab.pro else 4096
        line = sys.stdin.buffer.readline(maximum + 1)
        if not line or len(line) > maximum:
            break
        request = json.loads(line)
        try:
            row = lab.command(request["action"], request)
        except Exception as err:
            row = {"error": type(err).__name__}
        a.emit(**row)
    os._exit(0)


if __name__ == "__main__":
    main()
