"""Extensión de la MDB de ingeniería, sin modificar el perfil binario de etapa 6."""

from xml.etree import ElementTree as ET

from integraciones.ingenieria import xmldb
from socl.avanzado.diccionario import COMANDOS, PARAMETROS

ROOT = "/Austral6/"
NS = "http://www.omg.org/spec/XTCE/20180204"
GROUND = {
    "GND_NOW_MS": "Reloj simulado de tierra en tiempo UNIX",
    "GND_AGE_MS": "Edad de la generación más reciente, −1 si falta telemetría",
    "GND_CONTACT": "Contacto previsto por el centro",
    "GND_SERVICE": "Servicio de recepción disponible",
    "GND_LIVE": "Pulso de Control recibido hace menos de 15 s civiles",
    "GND_STALE": "Sin muestra reciente o sin pulso de Control",
    "GND_LOSS": "Pérdida de servicio o telemetría vieja durante contacto",
    "GND_GAPS": "Secuencias faltantes entre la menor y la mayor recibidas",
    "GND_DUPLICATES": "Recepciones de secuencias ya vistas",
    "GND_LATE": "Recepciones demoradas más de 5 s simulados",
    "GND_ORDER": "Secuencias nuevas menores que la máxima recibida",
    "GND_COUNT": "Recepciones totales incluidas las repeticiones",
}


def _ground(root):
    types = root.find(".//{*}ParameterTypeSet")
    params = root.find(".//{*}ParameterSet")
    for name, description in GROUND.items():
        typ = ET.SubElement(
            types, "IntegerParameterType", name="DT_" + name, signed="true", sizeInBits="64"
        )
        if name.endswith("_MS"):
            ET.SubElement(ET.SubElement(typ, "UnitSet"), "Unit").text = "ms"
        if name == "GND_LOSS":
            ranges = ET.SubElement(ET.SubElement(typ, "DefaultAlarm"), "StaticAlarmRanges")
            ET.SubElement(ranges, "WarningRange", maxInclusive="0")
        param = ET.SubElement(
            params,
            "Parameter",
            name=name,
            parameterTypeRef="DT_" + name,
            shortDescription="Tierra · " + description,
        )
        ET.SubElement(param, "ParameterProperties", dataSource="local", persistence="false")


def _arg(types, name, p):
    kind = p["kind"]
    t = {"enum": "Enumerated", "int": "Integer", "str": "String", "bool": "Boolean"}[kind]
    typ = ET.SubElement(types, t + "ArgumentType", name=name)
    if kind == "str":
        encoding = ET.SubElement(typ, "StringDataEncoding", encoding="UTF-8")
        ET.SubElement(
            ET.SubElement(ET.SubElement(encoding, "SizeInBits"), "Fixed"), "FixedValue"
        ).text = "96"
        ET.SubElement(typ, "SizeRangeInCharacters", minInclusive="1", maxInclusive="12")
    else:
        ET.SubElement(typ, "IntegerDataEncoding", sizeInBits="8", encoding="unsigned")
        if kind == "enum":
            choices = ET.SubElement(typ, "EnumerationList")
            for n, label in enumerate(p["choices"]):
                ET.SubElement(choices, "Enumeration", value=str(n), label=label)
        elif kind == "int":
            typ.set("signed", "false")
            ET.SubElement(typ, "ValidRange", minInclusive=str(p["min"]), maxInclusive=str(p["max"]))


def diccionario():
    ET.register_namespace("", NS)
    root = ET.fromstring(xmldb())
    _ground(root)
    tm = ET.SubElement(root, "CommandMetaData")
    types = ET.SubElement(tm, "ArgumentTypeSet")
    commands = ET.SubElement(tm, "MetaCommandSet")
    for index, (code, c) in enumerate(sorted(COMANDOS.items()), 1):
        command = ET.SubElement(commands, "MetaCommand", name=code, shortDescription=c["label"])
        if c["args"]:
            args = ET.SubElement(command, "ArgumentList")
            for field, spec in c["args"].items():
                ref = "TC_" + code + "_" + field
                _arg(types, ref, spec)
                ET.SubElement(
                    args,
                    "Argument",
                    name=field,
                    argumentTypeRef=ref,
                    shortDescription=spec["label"],
                )
        # El contenedor es un identificador local de catálogo. El enlace sólo
        # admite argumentos tipados de PreparedCommand, nunca transporte binario.
        container = ET.SubElement(command, "CommandContainer", name="Solicitud_" + code)
        entries = ET.SubElement(container, "EntryList")
        ET.SubElement(
            entries, "FixedValueEntry", name="indice", binaryValue=f"{index:02X}", sizeInBits="8"
        )
        for field in c["args"]:
            ET.SubElement(entries, "ArgumentRefEntry", argumentRef=field)
        if c["critical"]:
            ET.SubElement(
                command,
                "DefaultSignificance",
                consequenceLevel="critical",
                reasonForWarning="Requiere aprobación independiente en el turno SOCL.",
            )
    ET.indent(root)
    return ET.tostring(root, encoding="utf-8", xml_declaration=True)


def listas():
    groups = {
        "01 Estado de misión": [
            "seq",
            "utc",
            "received",
            "wall",
            "OBC_MODE",
            "EPS_SOC",
            "EPS_NET",
            "TCS_BAT_A",
            "TCS_BAT_B",
            "ADCS_ERROR",
            "OBC_FREE",
            "FDIR_ACTIVE",
        ],
        "02 Regulación térmica": [
            "TCS_BAT_CMD",
            "TCS_BAT_ON",
            "TCS_BAT_ISO",
            "EPS_W_BAT",
            "TCS_BAT_A",
            "Q_TCS_BAT_A",
            "TCS_BAT_B",
            "Q_TCS_BAT_B",
            "TCS_PACK",
            "FDIR_TCS_HOT",
        ],
        "03 Verificación de TC": [
            "seq",
            "utc",
            "OBC_TC_COUNT",
            "OBC_TC_TAG",
            "OBC_MODE",
            "PAY_TAG",
            "PAY_RESULT",
            "FDIR_ACK_MASK",
            "FDIR_ACTIVE",
        ],
        "04 Tiempo y enlace": [
            "seq",
            "count",
            "utc",
            "received",
            "wall",
            "COMMS_TM_SEQ",
            "COMMS_QUALITY",
            "COMMS_MISSED",
            "COMMS_ERRORS",
        ],
        "05 Recepción en tierra": list(GROUND),
    }
    for g in sorted({s["subsystem"] for s in PARAMETROS.values()}):
        groups[g] = [k for k, s in PARAMETROS.items() if s["subsystem"] == g]
    return {name: [ROOT + k for k in values] for name, values in groups.items()}
