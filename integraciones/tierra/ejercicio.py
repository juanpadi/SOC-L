"""Tres pruebas reales en una copia de aula, sin mandos al segmento operativo."""

import json
import subprocess
from datetime import UTC, datetime

from scripts.requisitos import checked_node

from .acceso import connect
from .entorno import HERE, safe

EXPECTED = {
    "D": "Zabbix cambia a problema y vuelve a normal tras recuperar el servicio HTTP.",
    "E": "Wazuh registra el alta MFA. La consola oficial retira la sesión y deshabilita la cuenta.",
    "F": "FIM detecta el archivo de texto. El aislamiento corta HTTP. Tras cuarentena el enlace se recupera.",
}


def stamp():
    return datetime.now(UTC).isoformat(timespec="milliseconds").replace("+00:00", "Z")


def require(ok, detail):
    if not ok:
        raise RuntimeError("Verificación incompleta. " + detail)


def result(case, ok, **obs):
    return {"ok": bool(ok), "expected": EXPECTED[case], "observed": obs, "at": stamp()}


def service(down, diagnosis, up, check):
    return result(
        "D",
        down["problem"]
        and down["value"] == 0
        and not diagnosis["process"]
        and not diagnosis["http"]
        and diagnosis["link"]
        and not diagnosis["listening"]
        and up["process"]
        and up["listening"]
        and up["http"]
        and not check["problem"]
        and check["value"] == 1
        and check["at"] > down["at"],
        problem_at=down["at"],
        http_down=not diagnosis["http"],
        process_absent=not diagnosis["process"],
        network_up=diagnosis["link"],
        diagnostic_lines=diagnosis["log_lines"],
        http_recovered=up["http"],
        listening=up["listening"],
        zabbix_recovered_at=check["at"],
        value_before=down["value"],
        value_after=check["value"],
    )


def identity(before, after, alarm, logout, disable, ended, denied):
    return result(
        "E",
        before["sessions"] == 1
        and before["enabled"]
        and alarm["rule"] == "110725"
        and logout == 204
        and disable == 204
        and ended
        and denied
        and not after["enabled"]
        and after["sessions"] == 0
        and after["logout_audit"]
        and after["update_audit"],
        sessions_before=before["sessions"],
        sessions_after=after["sessions"],
        enabled_after=after["enabled"],
        admin_logout=logout,
        admin_disable=disable,
        new_login_required=ended,
        console_denied_to_operator=denied,
        admin_event_logout=after["logout_audit"],
        admin_event_update=after["update_audit"],
        rule=alarm["rule"],
        action="UPDATE_TOTP",
        wazuh_at=alarm["timestamp"],
    )


def endpoint(created, alert, isolated, custody, reconnected, removed, check):
    return result(
        "F",
        alert["rule"] == "554"
        and not isolated["link"]
        and not isolated["http"]
        and isolated["process"]
        and isolated["listening"]
        and custody["absent"]
        and custody["intact"]
        and reconnected["link"]
        and reconnected["http"]
        and removed["rule"] == "553"
        and check["value"] == 1
        and not check["problem"],
        artifact_sha256=created["sha256"],
        added_rule=alert["rule"],
        added_at=alert["timestamp"],
        link_down=not isolated["link"],
        http_interrupted=not isolated["http"],
        process_alive=isolated["process"],
        custody_intact=custody["intact"],
        original_absent=custody["absent"],
        removed_rule=removed["rule"],
        removed_at=removed["timestamp"],
        http_recovered=reconnected["http"],
        zabbix_ok=check["value"] == 1,
    )


def exercise_e(channel, d, op, pwd, epwd, dest, *, engineering=None, engineering_only=False):
    auth = False
    cli = {
        "user": d.target,
        "password": pwd,
        "name": d.admin,
        "op": d.test_password,
        "epwd": epwd,
        "evidence": str(safe(dest / "consola.png")) if dest else None,
        "waitEngineering": engineering is not None,
        "engineeringOnly": engineering_only,
    }
    with (
        connect(op),
        subprocess.Popen(
            [
                checked_node(),
                str(HERE / "validar.cjs"),
                "profesional" if op.ip == "127.0.0.12" else "aula",
            ],
            stdin=subprocess.PIPE,
            stdout=subprocess.PIPE,
            stderr=subprocess.DEVNULL,
            creationflags=subprocess.CREATE_NO_WINDOW,
        ) as browser,
    ):
        try:
            browser.stdin.write((json.dumps(cli) + "\n").encode())
            browser.stdin.flush()
            denied = ended = False
            logout = disable = 0
            for line in browser.stdout:
                msg = json.loads(line)
                if msg.get("error"):
                    raise RuntimeError("Fase de navegador fallida: " + msg["step"])
                if msg.get("engineer"):
                    op.require()
                    if engineering:
                        engineering()
                        op.require()
                        browser.stdin.write(b"continue\n")
                        browser.stdin.flush()
                if msg.get("denied") or msg.get("forbidden"):
                    denied = True
                if msg.get("auth"):
                    op.require()
                    before = d.state()
                    alarm = channel.call("identidad", event=d.projected())
                    auth = True
                    browser.stdin.write(b"go\n")
                    browser.stdin.flush()
                if msg.get("step") == "revocar":
                    logout = msg.get("code", 0)
                if msg.get("step") == "deshabilitar":
                    disable = msg.get("code", 0)
                if msg.get("ended"):
                    ended = True
            if engineering_only:
                require(browser.wait(timeout=15) == 0, "Ingeniería.")
                return {}
            require(auth and browser.wait(timeout=15) == 0, "Consola de identidad.")
            return identity(before, d.state(), alarm, logout, disable, ended, denied)
        finally:
            if browser.poll() is None:
                browser.terminate()
                browser.wait(timeout=10)


def verify(channel, d, op, pwd, epwd, dest):
    print("E · Inicio nominativo con MFA, detección Wazuh y consola de administración.", flush=True)
    e = exercise_e(channel, d, op, pwd, epwd, dest)
    require(e["ok"], "Revocación o auditoría de Keycloak.")

    def act(action, **kw):
        op.require()
        return channel.call(action, **kw)

    print("D · Servicio de la estación de aula, Zabbix y recuperación.", flush=True)
    act("detener")
    down = channel.call("sonda", up=0)
    diagnosis = act("estado")
    act("registros")
    started = act("recuperar")
    case_d = service(down, diagnosis, started, channel.call("sonda", up=1))
    require(case_d["ok"], "Disponibilidad del servicio.")
    print("F · FIM, contención de la terminal, cuarentena y verificación.", flush=True)
    created = act("artefacto")
    alert = act("fim", rule="554")
    isolated = act("aislar")
    custody = act("cuarentena")
    reconnected = act("reconectar")
    removed = act("fim", rule="553")
    case_f = endpoint(created, alert, isolated, custody, reconnected, removed, act("sonda", up=1))
    require(case_f["ok"], "Recuperación de la terminal.")
    return {"D": case_d, "E": e, "F": case_f}
