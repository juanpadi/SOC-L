"""Preparación offline del RBAC local con el intérprete de Wazuh Manager 4.14.11."""

import json
import sys
from pathlib import Path


def preparar(solo_saml=False):
    # Se ejecuta con el servicio detenido. No llega a escuchar con claves iniciales.
    from wazuh.rbac.orm import (
        AuthenticationManager,
        RolesManager,
        RolesRulesManager,
        RulesManager,
        SecurityError,
        check_database_integrity,
    )

    if Path("/etc/socl/entorno").read_text().strip() != "SOCL-Lab-v1":
        raise SystemExit("Entorno incorrecto.")
    check_database_integrity()
    if solo_saml:
        nombre = "socl_saml_consulta"
        patron = {"FIND": {"backend_roles": "wazuh-lectura"}}
    else:
        claves = json.loads(Path("/etc/socl/wazuh/claves.json").read_text())
        with AuthenticationManager() as usuarios:
            for cuenta in ("wazuh", "wazuh-wui"):
                if not usuarios.update_user(usuarios.get_user(cuenta)["id"], claves[cuenta]):
                    raise RuntimeError("No se pudo configurar la cuenta de la API.")
        nombre = "socl_consulta"
        patron = {"FIND": {"user_name": "socl_lector"}}
    with RolesManager() as roles:
        lectura = roles.get_role("readonly")["id"]
    with RulesManager() as reglas:
        regla = reglas.get_rule_by_name(nombre)
        if regla == SecurityError.RULE_NOT_EXIST:
            if reglas.add_rule(nombre, patron) is not True:
                raise RuntimeError("No se pudo crear la regla de lectura.")
            regla = reglas.get_rule_by_name(nombre)
        if regla["rule"] != patron:
            raise RuntimeError("Regla inesperada.")
    with RolesRulesManager() as enlaces:
        estado = enlaces.add_rule_to_role(regla["id"], lectura)
        if estado is not True and estado != SecurityError.ALREADY_EXIST:
            raise RuntimeError("No se pudo asociar el rol de lectura.")


if __name__ == "__main__":
    preparar(sys.argv[1:] == ["--saml"])
