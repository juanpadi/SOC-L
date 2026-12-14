"""Prueba nativa de MFA, JIT, permisos, salida y baja con una identidad descartable."""

import json
import os
import subprocess
import tempfile
from pathlib import Path
from uuid import UUID

from integraciones.identidad import BASE, admin, safe
from integraciones.laboratorio.linux import WSL
from integraciones.zabbix.cliente_saml import guest
from scripts.requisitos import checked_node

USER = "ensayo-zabbix"
HERE = Path(__file__).resolve().parent

# El identificador viaja sólo por stdin. La baja requiere tanto la marca del
# ensayo en la unidad del proyecto como la pertenencia al directorio SAML correspondiente en Linux.
CHECK = """
from pathlib import Path
import sys
if Path("/etc/socl/entorno").read_text().strip() != "SOCL-Lab-v1":
    sys.exit(1)
sys.path.insert(0,"/opt/socl/zabbix")
from saml import session,directories,GROUP,ROLE,restricted
key = sys.stdin.read()
with session() as api:
    rows = api("user.get",filter={"username":[key]},
        output=["userid","userdirectoryid","roleid"],selectUsrgrps=["name","users_status"])
    result = "ausente"
    if rows:
        row = rows[0]
        if len(rows)!=1 or row["userdirectoryid"]!=directories(api)[0]["userdirectoryid"]:
            sys.exit(2)
        if sys.argv[1]=="limpiar":
            api("user.delete", _ids=[row["userid"]])
            if api("user.get",filter={"username":[key]},countOutput=True)!="0":
                sys.exit(3)
        elif [g["name"] for g in row["usrgrps"]]==[GROUP]:
            if row["roleid"]!=api("role.get",filter={"name":[ROLE]})[0]["roleid"] or not restricted(api):
                sys.exit(4)
            result = "consulta"
        elif [g["users_status"] for g in row["usrgrps"]]==["1"]:
            result = "inhabilitado"
        else:
            sys.exit(5)
if sys.argv[1]=="estado":
    with session(viewer=True) as api:
        if not api("host.get",filter={"host":["SOCL-etapa4"]},output=["hostid"]):
            sys.exit(6)
print(result)
"""


def _verified(name):
    uid = json.loads(admin._test_path(name).read_bytes())["id"]
    if str(UUID(uid)) != uid or (admin.find(name) or {}).get("id") != uid:
        raise ValueError("El usuario no coincide con el alta de ensayo.")
    return uid


def _jit(name, action="estado"):
    result = subprocess.run(
        [*WSL, "python3", "-B", "-c", CHECK, action],
        input=_verified(name).encode("ascii"),
        capture_output=True,
        timeout=30,
    )
    if result.returncode:
        raise RuntimeError("No se pudo comprobar el alta JIT y el acceso local.")
    return result.stdout.decode("ascii").strip()


def limpiar(name):
    """Llamar antes de admin.remove_test(name), también tras un acceso conjunto."""
    if _jit(name, "limpiar") != "ausente":
        raise RuntimeError("Persistió una cuenta JIT de ensayo.")


def browser(mode):
    temp = safe(BASE / "tmp")
    with tempfile.TemporaryDirectory(dir=temp) as profile:
        env = os.environ.copy()
        for k in ("HOME", "USERPROFILE", "TEMP", "TMP", "TMPDIR", "LOCALAPPDATA", "APPDATA"):
            env[k] = profile
        env["PLAYWRIGHT_BROWSERS_PATH"] = str(BASE.parent / "browsers")
        env["NODE_DISABLE_COMPILE_CACHE"] = "1"
        result = subprocess.run(
            [checked_node(), HERE / "probar_saml.cjs", mode],
            cwd=HERE.parents[1],
            env=env,
            capture_output=True,
            timeout=100,
        )
        if result.returncode:
            raise RuntimeError("Falló el ensayo SAML de navegador en modo " + mode)
        return json.loads(result.stdout)


def probar():
    report = json.loads(guest("estado"))
    admin.test_user(USER, ["zabbix-lectura"])
    try:
        report.update(browser("consulta"))
        report["jit"] = _jit(USER) == "consulta"
        groups = admin.request("GET", "/groups")
        gid = next(g["id"] for g in groups if g["name"] == "zabbix-lectura")
        admin.request("DELETE", f"/users/{_verified(USER)}/groups/{gid}")
        report.update(browser("sin-grupo"))
        report["deprovisioned"] = _jit(USER) == "inhabilitado"
    finally:
        try:
            limpiar(USER)
        finally:
            admin.remove_test(USER)
    report["removed"] = admin.find(USER) is None
    if not all(report.values()):
        raise RuntimeError("Verificación SAML incompleta.")
    return report


if __name__ == "__main__":
    print(json.dumps(probar()))
