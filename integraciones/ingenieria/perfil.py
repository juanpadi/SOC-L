"""Perfil de recepción SOCL 6. Un único esquema produce octetos y XTCE."""

import hashlib
import json
import math
import struct
import xml.etree.ElementTree as ET
from binascii import crc_hqx
from functools import lru_cache

from socl.avanzado.diccionario import PARAMETROS

APID = 43
PROFILE = 6
LIMIT = 2048
MAX_MS = 4102444799999  # Fin de 2099 UTC
MAX_SEQ = 2**31 - 1  # GenericPacketPreprocessor materializa la secuencia en int.
PERIOD_MS = 5000
QUALITY = ("GOOD", "SUSPECT", "INVALID")
TAGS = ("seq", "utc", "received", "wall")
KEYS = {*TAGS, "values", "quality"}
CHANNELS = tuple(sorted(PARAMETROS))
KINDS = {"int": "q", "float": "d", "bool": "B", "enum": "B"}
DATA = struct.Struct(">" + "".join(KINDS[PARAMETROS[k]["kind"]] for k in CHANNELS))
HEADER = struct.Struct(">HHHIQQQBI")
SIZE = HEADER.size + DATA.size + len(CHANNELS) + 2
FINGERPRINT = int.from_bytes(
    hashlib.sha256(json.dumps(PARAMETROS, sort_keys=True, separators=(",", ":")).encode()).digest()[
        :4
    ],
    "big",
)


def check(condition, error):
    if not condition:
        raise ValueError(error)


def _value(name, number, decode=False):
    spec = PARAMETROS[name]
    kind = spec["kind"]
    if kind == "int":
        # La referencia independiente en Open MCT representa enteros exactos de 53 bits.
        check(type(number) is int and abs(number) < 2**53, name)
    elif kind == "float":
        check(type(number) in (float, int) and abs(number) < 2**53 and math.isfinite(number), name)
    elif kind == "bool":
        if decode:
            check(number in (0, 1), name)
            return bool(number)
        check(type(number) is bool, name)
    else:
        choices = spec["choices"]
        if decode:
            check(number < len(choices), name)
            return choices[number]
        check(type(number) is str and number in choices, name)
        return choices.index(number)
    return number


def validate(row):
    check(type(row) is dict and row.keys() == KEYS, "Campos incompatibles con el perfil 6.")
    check(type(row["seq"]) is int and 1 <= row["seq"] <= MAX_SEQ, "Secuencia inválida.")
    for key in TAGS[1:]:
        check(type(row[key]) is int and 0 < row[key] <= MAX_MS, key)
    check(row["received"] >= row["utc"], "Recepción anterior a generación.")
    values, quality = row["values"], row["quality"]
    check(type(values) is dict and values.keys() == PARAMETROS.keys(), "Diccionario incompleto.")
    check(
        type(quality) is dict
        and quality.keys() <= values.keys()
        and all(q in QUALITY[1:] for q in quality.values()),
        "Calidad no canónica.",
    )
    return values, quality


def encode_tm(row):
    """Codifica una recepción simulada. Los límites de alarma no recortan valores."""
    values, quality = validate(row)
    header = HEADER.pack(
        APID,
        0xC000 | (row["seq"] & 0x3FFF),
        SIZE - 7,
        *(row[k] for k in TAGS),
        PROFILE,
        FINGERPRINT,
    )
    data = DATA.pack(*(_value(k, values[k]) for k in CHANNELS))
    states = bytes(QUALITY.index(quality.get(k, "GOOD")) for k in CHANNELS)
    body = header + data + states
    return body + crc_hqx(body, 0xFFFF).to_bytes(2, "big")


def decode_tm(packet):
    check(type(packet) is bytes and len(packet) == SIZE, "Longitud de paquete inválida.")
    check(crc_hqx(packet, 0xFFFF) == 0, "CRC de paquete inválido.")
    apid, count, length, seq, utc, received, wall, profile, code = HEADER.unpack_from(packet)
    check(
        (apid, count, length, profile, code)
        == (APID, 0xC000 | (seq & 0x3FFF), SIZE - 7, PROFILE, FINGERPRINT),
        "Cabecera o revisión del perfil incompatible.",
    )
    data = DATA.unpack_from(packet, HEADER.size)
    values = {k: _value(k, v, True) for k, v in zip(CHANNELS, data, strict=True)}
    states = packet[HEADER.size + DATA.size : -2]
    check(max(states) < len(QUALITY), "Estado de calidad inválido.")
    quality = {k: QUALITY[v] for k, v in zip(CHANNELS, states, strict=True) if v}
    row = dict(seq=seq, utc=utc, received=received, wall=wall, values=values, quality=quality)
    validate(row)
    return row


def analizar(rows, *, now=None):
    """Diagnóstico de la ventana en orden de entrega, sin completar huecos ni borrar copias."""
    check(len(rows) <= LIMIT, "Demasiadas recepciones.")
    seen = {}
    duplicates = conflicts = late = out_of_order = previous = 0
    for row in rows:
        values, quality = validate(row)
        for k, v in values.items():
            _value(k, v)
        seq = row["seq"]
        sample = (row["utc"], values, quality)
        if seq in seen:
            if seen[seq] == sample:
                duplicates += 1
            else:
                conflicts += 1
        else:
            seen[seq] = sample
            out_of_order += seq < previous
            previous = max(previous, seq)
        late += row["received"] - row["utc"] > PERIOD_MS
    times = [r["utc"] for r in rows]
    newest = max(rows, key=lambda r: (r["utc"], r["seq"]), default=None)
    age = now - newest["utc"] if now is not None and newest is not None else None
    if age is not None:
        check(age >= 0, "Reloj simulado anterior a la generación.")
    return dict(
        packets=len(rows),
        parameters=len(CHANNELS),
        packet_bytes=SIZE,
        first_utc=min(times, default=None),
        last_utc=max(times, default=None),
        missing=(max(seen) - min(seen) + 1 - len(seen)) if seen else 0,
        duplicates=duplicates,
        conflicts=conflicts,
        out_of_order=out_of_order,
        late=late,
        distinct=len(seen),
        invalid=sum(q == "INVALID" for r in rows for q in r["quality"].values()),
        suspect=sum(q == "SUSPECT" for r in rows for q in r["quality"].values()),
        age_ms=age,
        stale=None if age is None else sum(age > p["max_age"] * 1000 for p in PARAMETROS.values()),
    )


def _fields():
    for name, bits in [
        ("version", 3),
        ("type", 1),
        ("secondary", 1),
        ("apid", 11),
        ("flags", 2),
        ("count", 14),
        ("length", 16),
        ("seq", 32),
        ("utc", 64),
        ("received", 64),
        ("wall", 64),
        ("profile", 8),
        ("schema", 32),
    ]:
        yield name, bits, dict(kind="uint", unit="ms" if bits == 64 else "")
    for key in CHANNELS:
        spec = PARAMETROS[key]
        yield key, struct.calcsize(">" + KINDS[spec["kind"]]) * 8, spec
    for key in CHANNELS:
        yield f"Q_{key}", 8, dict(kind="enum", choices=QUALITY, label=f"Calidad de {key}")
    yield "crc", 16, dict(kind="uint")


def _data_type(types, name, bits, spec):
    kind = spec["kind"]
    tag, attrs = {
        "bool": ("Boolean", dict(oneStringValue="true", zeroStringValue="false")),
        "float": ("Float", dict(sizeInBits="64")),
        "int": ("Integer", dict(sizeInBits="64", signed="true")),
        "uint": ("Integer", dict(sizeInBits=str(max(32, bits)), signed="false")),
        "enum": ("Enumerated", {}),
    }[kind]
    el = ET.SubElement(types, f"{tag}ParameterType", name=f"DT_{name}", **attrs)
    if spec.get("unit"):
        ET.SubElement(ET.SubElement(el, "UnitSet"), "Unit").text = spec["unit"]
    if kind == "float":
        ET.SubElement(el, "FloatDataEncoding", sizeInBits="64", encoding="IEEE754_1985")
    else:
        ET.SubElement(
            el,
            "IntegerDataEncoding",
            sizeInBits=str(bits),
            encoding="twosComplement" if kind == "int" else "unsigned",
        )
    if kind == "enum":
        choices = ET.SubElement(el, "EnumerationList")
        for n, choice in enumerate(spec["choices"]):
            ET.SubElement(choices, "Enumeration", value=str(n), label=choice)
    if kind in ("float", "int"):
        limits = {f"{k}Inclusive": str(spec[k]) for k in ("min", "max") if spec.get(k) is not None}
        if limits:
            ranges = ET.SubElement(ET.SubElement(el, "DefaultAlarm"), "StaticAlarmRanges")
            ET.SubElement(ranges, "WarningRange", **limits)


@lru_cache(maxsize=1)
def xmldb():
    """Genera sólo telemetría. Los valores ya están calibrados en la nave simulada."""
    root = ET.Element("SpaceSystem", name="Austral6", xmlns="http://www.omg.org/spec/XTCE/20180204")
    tm = ET.SubElement(root, "TelemetryMetaData")
    types = ET.SubElement(tm, "ParameterTypeSet")
    params = ET.SubElement(tm, "ParameterSet")
    container = ET.SubElement(
        ET.SubElement(tm, "ContainerSet"),
        "SequenceContainer",
        name="TM",
        shortDescription=f"APID {APID} · SOCL 6 · {FINGERPRINT:08x}",
    )
    entries = ET.SubElement(container, "EntryList")
    start = 0
    for name, bits, spec in _fields():
        _data_type(types, name, bits, spec)
        title = " · ".join(str(spec[k]) for k in ("subsystem", "label", "origin") if k in spec)
        ET.SubElement(
            params,
            "Parameter",
            name=name,
            parameterTypeRef=f"DT_{name}",
            shortDescription=title or name,
        )
        entry = ET.SubElement(entries, "ParameterRefEntry", parameterRef=name)
        offset = ET.SubElement(
            entry, "LocationInContainerInBits", referenceLocation="containerStart"
        )
        ET.SubElement(offset, "FixedValue").text = str(start)
        start += bits
    check(start == SIZE * 8, "Desajuste entre XTCE y perfil binario.")
    ET.indent(root)
    return ET.tostring(root, encoding="utf-8", xml_declaration=True)
