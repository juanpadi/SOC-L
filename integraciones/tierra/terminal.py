"""Terminal cerrada de ingeniería. Cada opción está vinculada a un recurso del aula."""

import json
import os

from .acceso import START, connect
from .ejercicio import endpoint, result, service, stamp
from .entorno import safe
from .identidad import AUTH, CONSOLE, IP, OPERATOR, PRO

MENU = """
  estado       ps, ss, ip y petición HTTP a la estación de aula
  registros    últimas entradas de nginx en la terminal
  zabbix       último valor, antigüedad y problema real del equipo SOCL-Aula
  wazuh        reglas de identidad y FIM en el gestor del aula
  identidad    sesiones y auditoría de la cuenta de ejercicio
  recuperar    reponer configuración validada y arrancar nginx detenido
  aislar       bajar sólo la interfaz aula-ep del terminal
  cuarentena   trasladar únicamente el archivo de texto reconocido
  reconectar   levantar aula-ep y comprobar conexión del agente
  verificar    revisar la recuperación y registrar evidencia
  ayuda        volver a mostrar las operaciones permitidas
  salir        cerrar el entorno desechable
"""
ALLOWED = {
    "estado",
    "registros",
    "zabbix",
    "wazuh",
    "identidad",
    "recuperar",
    "aislar",
    "cuarentena",
    "reconectar",
    "verificar",
}
CHANGE = {"recuperar", "aislar", "cuarentena", "reconectar"}


def native_console(channel, op, audit):
    op.require()
    catalog = channel.call("pro-list")["commands"]
    print("Ingeniería de estación · Linux. Escribí ayuda para ver comandos y salir para volver.")
    while True:
        text = input("ingenieria@estacion $ ").strip()
        if text in ("salir", "exit"):
            return
        if text == "ayuda":
            print("\n".join(sorted(catalog)))
            continue
        if text not in catalog:
            print("El comando o los argumentos no están habilitados para esta sesión.")
            audit("linux:denegada", False)
            continue
        payload = {"command": text}
        if text.startswith("ed "):
            line = input("ed · línea a reemplazar > ").strip()
            if not line.isdigit() or len(line) > 3:
                continue
            payload["edit"] = [
                int(line),
                input("ed · nuevo valor de la directiva autorizada > ").strip(),
            ]
        if text.startswith(("cp ", "ed ", "nginx -c ")):
            if input("Confirmá la intervención escribiendo SI > ").strip() != "SI":
                audit("linux:" + text, False)
                continue
        try:
            op.require()
            result = channel.call("pro-command", **payload)
            print(result["output"], end="" if result["output"].endswith("\n") else "\n")
            print("Estado de salida", result["code"])
            audit("linux:" + text, result["code"] == 0)
        except RuntimeError:
            audit("linux:" + text, False)
            print(
                "No se confirmó la operación. Revisá los permisos y las condiciones del servicio."
            )


def interactive(channel, d, op, exercise, dest, *, integrada=False, profesional=False):
    ip = PRO if profesional else IP
    cases = {}
    facts = {}

    def identify():
        print(
            "Abrí una ventana privada para la cuenta de ingeniería.",
            START.replace(IP, ip),
            flush=True,
        )
        with connect(op) as connected:
            if not connected.wait(240):
                raise TimeoutError("No se completó el inicio de sesión.")
            op.require()

    identify()
    print("Administración de seguridad en otro perfil de navegador", CONSOLE.replace(IP, ip))
    print("Cuenta de ejercicio", OPERATOR, "en otro perfil", AUTH.replace(IP, ip) + "/account/")
    print("Cerrá los perfiles al terminar. Límite de la autorización de ingeniería, 15 minutos.")

    def audit(action, ok):
        row = {
            "at": stamp(),
            "action": action,
            "ok": ok,
            "actor": d.engineer if action not in {"inicio", "ejercicio"} else "aula",
        }
        with safe(dest / "bitacora.jsonl").open("a", encoding="utf8") as f:
            f.write(json.dumps(row, ensure_ascii=True) + "\n")
            f.flush()
            os.fsync(f.fileno())

    audit("inicio", True)
    if exercise == "servicio":
        channel.call("pro-stop" if profesional else "detener")
    elif exercise == "integridad":
        facts["created"] = channel.call("artefacto")
    elif exercise == "red":
        channel.call("aislar")
    audit("ejercicio", True)

    def events():
        if exercise == "identidad" and not facts.get("alarm"):
            try:
                projected = d.projected()
            except RuntimeError:
                return
            facts["alarm"] = channel.call("identidad", event=projected)
            facts["before"] = d.state()
        if exercise == "integridad":
            for row in channel.call("wazuh")["alerts"]:
                if row["rule"] in ("554", "553"):
                    facts["added" if row["rule"] == "554" else "removed"] = row

    def command(action):
        op.require()
        if action in ("wazuh", "identidad", "verificar"):
            events()
        if action == "identidad":
            return d.state()
        if action == "verificar":
            check = channel.call("zabbix")
            state = channel.call("estado")
            if (
                not check["valid"]
                or not -2 <= check["age_s"] <= 10
                or check["measured"] <= facts.get("reconnected", 0)
            ):
                raise RuntimeError("Esperá una lectura actual de Zabbix.")
            check["at"] = check["changed"]
            if exercise == "servicio":
                cases["D"] = service(facts["down"], facts["diagnosis"], state, check)
            elif exercise == "integridad":
                cases["F"] = endpoint(
                    facts["created"],
                    facts["added"],
                    facts["isolation"],
                    facts["custody"],
                    state,
                    facts["removed"],
                    check,
                )
            elif exercise == "identidad":
                first = facts["before"]
                last = d.state()
                cases["E"] = result(
                    "E",
                    first["sessions"] > 0
                    and last["sessions"] == 0
                    and not last["enabled"]
                    and last["logout_audit"]
                    and last["update_audit"],
                    rule=facts["alarm"]["rule"],
                    sessions_before=first["sessions"],
                    sessions_after=last["sessions"],
                    enabled_after=last["enabled"],
                    admin_event_logout=last["logout_audit"],
                    admin_event_update=last["update_audit"],
                )
            return {"cases": cases, "zabbix": check, "station": state}
        if action in CHANGE:
            reason = input("Justificación breve sin datos sensibles. Vacío cancela > ").strip()
            if not reason:
                return {"cancelada": True}
            with safe(dest / "decisiones.jsonl").open("a", encoding="utf8") as f:
                f.write(
                    json.dumps({"at": stamp(), "action": action, "reason": reason[:240]}) + "\n"
                )
            # La sesión puede haber cambiado mientras se documentaba la decisión.
            op.require()
        if action == "reconectar" and exercise == "integridad" and "custody" not in facts:
            raise RuntimeError("No se confirmó la cuarentena.")
        change = channel.call(action)
        if exercise == "servicio":
            if action == "estado" and not change["http"]:
                facts["diagnosis"] = change
            if action == "zabbix" and change["problem"] and not change["value"]:
                facts["down"] = dict(change, at=change["changed"])
        if action == "aislar":
            facts["isolation"] = change
        elif action == "cuarentena":
            facts["custody"] = change
        elif action == "reconectar":
            facts["reconnected"] = change["changed"]
        return change

    hidden = {"recuperar"} if profesional else set()
    if profesional and not getattr(channel, "_cyber", True):
        hidden.update(("wazuh", "cuarentena", "identidad"))
    menu = MENU
    if profesional:
        menu = (
            "\n".join(
                line
                for line in MENU.splitlines()
                if not line.strip() or line.split()[0] not in hidden
            )
            + "\n  linux        abrir la terminal de ingeniería\n"
        )
    print(menu)
    additional = {"recursos", "configuracion", "reanudar"} if integrada else set()
    guidance = "  recursos     memoria proporcional y espacio libre\n  configuracion   nginx de la estación y huella\n  reanudar     renovar la autorización por MFA"
    if integrada:
        print(guidance)
    while True:
        action = input("Tierra > ").strip().lower()
        if action == "salir":
            break
        if action == "ayuda":
            print(menu)
            if integrada:
                print(guidance)
            continue
        if profesional and action == "linux":
            try:
                native_console(channel, op, audit)
            except (RuntimeError, ValueError, PermissionError, OSError):
                print("Acceso de ingeniería no confirmado. Revisá la sesión.")
            continue
        if action in hidden or action not in ALLOWED | additional:
            print("Opción desconocida. Escribí ayuda.")
            continue
        try:
            if action == "reanudar":
                identify()
                audit(action, True)
                continue
            row = command(action)
            print(json.dumps(row, ensure_ascii=False, indent=2))
            audit(action, not row.get("cancelada"))
        except PermissionError:
            audit(action, False)
            if integrada:
                print("Acceso denegado. Usá reanudar con tu sesión de ingeniería o salir.")
                continue
            print("La autorización ya no está vigente. Se cierra el aula.")
            break
        except (RuntimeError, KeyError, TimeoutError):
            audit(action, False)
            print("No se confirmó la acción. Revisá el estado y la evidencia antes de continuar.")
    return cases
