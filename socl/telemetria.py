"""Lote de TM sintética y lector independiente del subconjunto XTCE de ÑANDÚ-1."""

import hashlib
import json
import os
import re
import sqlite3
from binascii import crc_hqx
from dataclasses import dataclass
from decimal import Decimal, InvalidOperation
from pathlib import Path
from tempfile import TemporaryDirectory
from xml.etree import ElementTree as ET

from .archive import Archive, IntegrityFault, encode
from .exportar import archive_ref

XTCE = Path(__file__).resolve().parents[1] / "integraciones" / "yamcs" / "socl.xml"
_NS = "{http://www.omg.org/spec/XTCE/20180204}"
_BYTES = 76
_BINARY = "telemetria.bin"
_REFERENCE = "referencia.jsonl"
_MANIFEST = "manifiesto.json"
_FIXED = dict(version=0, type=0, secondary=0, apid=42, flags=3, length=69, profile=1, reserved=0)
_UNITS = dict(
    utc="ms",
    t="s",
    solar="W",
    load="W",
    battery="%",
    voltage="V",
    temp="degC",
    lat="deg",
    lon="deg",
    alt_km="km",
    speed_kms="km/s",
    el="deg",
    az="deg",
    range_km="km",
)
_TM = set(_UNITS) | {"seq", "mode", "station", "sunlit", "heater"}


def _check(condition, message):
    if not condition:
        raise IntegrityFault(message)


def _one(node, path):
    found = node.findall(path, {"": _NS[1:-1]})
    _check(len(found) == 1, f"XTCE requiere un único elemento {path}.")
    return found[0]


@dataclass(frozen=True)
class _Field:
    name: str
    offset: int
    width: int
    signed: bool
    boolean: bool
    divisor: int | None
    labels: dict[int, str]

    def value(self, word):
        # Se extrae un rango de bits del entero completo, sin usar el Struct del emisor.
        raw = (word >> (_BYTES * 8 - self.offset - self.width)) & ((1 << self.width) - 1)
        if self.signed and raw & (1 << (self.width - 1)):
            raw -= 1 << self.width
        if self.boolean:
            return bool(raw)
        if self.labels:
            _check(raw in self.labels, f"Código desconocido en {self.name}.")
            return self.labels[raw]
        return raw / self.divisor if self.divisor else raw


def _field(name, node, offset):
    data = _one(node, "IntegerDataEncoding")
    size = int(data.attrib["sizeInBits"])
    kind = node.tag.removeprefix(_NS)
    signed = data.attrib["encoding"] == "twosComplement"
    _check(1 <= size <= 64, "Ancho inválido en XTCE.")
    _check(
        data.attrib["encoding"] in ("unsigned", "twosComplement")
        and data.get("byteOrder", "mostSignificantByteFirst") == "mostSignificantByteFirst"
        and data.get("bitOrder", "mostSignificantBitFirst") == "mostSignificantBitFirst",
        "Codificación XTCE fuera del perfil.",
    )
    labels, divisor = {}, None
    if kind == "FloatParameterType":
        term = _one(data, "DefaultCalibrator/PolynomialCalibrator/Term")
        factor = Decimal(term.attrib["coefficient"])
        _check(
            signed
            and size == 32
            and node.get("sizeInBits") == "64"
            and term.get("exponent") == "1"
            and factor in (1, Decimal(".001"), Decimal(".0001"), Decimal(".00001")),
            "Calibración XTCE fuera del perfil.",
        )
        divisor = int(1 / factor)
    elif kind == "EnumeratedParameterType":
        for item in _one(node, "EnumerationList"):
            number = int(item.attrib["value"])
            _check(
                item.tag == _NS + "Enumeration" and number not in labels, "Enumeración inválida."
            )
            labels[number] = item.attrib["label"]
        _check(not signed and size == 8 and labels, "Tipo enumerado inválido.")
    elif kind == "BooleanParameterType":
        _check(not signed and size == 1, "Indicador XTCE inválido.")
    else:
        _check(
            kind == "IntegerParameterType"
            and not signed
            and node.get("signed") == "false"
            and size <= int(node.attrib["sizeInBits"]),
            "Tipo entero XTCE inválido.",
        )
    return _Field(name, offset, size, signed, kind == "BooleanParameterType", divisor, labels)


class PerfilXTCE:
    """Lector de este diccionario de confianza. No implementa XTCE de propósito general."""

    def __init__(self, path: Path = XTCE):
        source = path.read_bytes()
        self.sha256 = hashlib.sha256(source).hexdigest()
        self.units = {}
        self.fields = []
        try:
            _check(b"<!" not in source, "El perfil no admite declaraciones DTD ni entidades.")
            self._load(ET.fromstring(source))
        except (ET.ParseError, KeyError, InvalidOperation, ValueError) as exc:
            raise IntegrityFault("Diccionario XTCE ilegible o incompleto.") from exc

    def _load(self, root):
        _check(
            root.tag == _NS + "SpaceSystem" and root.get("name") == "SOCL", "Sistema XTCE inválido."
        )
        metadata = _one(root, "TelemetryMetaData")
        _check(len(root) == 1 and len(metadata) == 3, "El perfil sólo admite definiciones de TM.")
        types = _one(metadata, "ParameterTypeSet")
        by_type = {item.attrib["name"]: item for item in types}
        params = _one(metadata, "ParameterSet")
        by_name = {p.attrib["name"]: by_type[p.attrib["parameterTypeRef"]] for p in params}
        expected = _TM | set(_FIXED) | {"count", "crc"}
        _check(
            len(by_type) == len(types)
            and len(by_name) == len(params)
            and by_name.keys() == expected,
            "Tipos o parámetros XTCE repetidos, desconocidos o ausentes.",
        )
        container = _one(metadata, "ContainerSet/SequenceContainer")
        _check(container.get("name") == "TM", "Se esperaba el contenedor /SOCL/TM.")
        remaining = by_name.copy()
        end = 0
        for entry in _one(container, "EntryList"):
            name = entry.attrib["parameterRef"]
            node = remaining.pop(name)
            position = _one(entry, "LocationInContainerInBits")
            offset = int(_one(position, "FixedValue").text or "")
            _check(
                entry.tag == _NS + "ParameterRefEntry"
                and position.get("referenceLocation") == "containerStart"
                and offset == end,
                f"Entrada XTCE no contigua o sin posición absoluta en {name}.",
            )
            if node.find(_NS + "UnitSet") is not None:
                self.units[name] = _one(node, "UnitSet/Unit").text
            field = _field(name, node, offset)
            self.fields.append(field)
            end = offset + field.width
        _check(
            not remaining and end == 8 * _BYTES and self.fields[-1].name == "crc",
            "Cobertura XTCE incompleta.",
        )
        _check(self.units == _UNITS, "Unidades XTCE incompatibles con SOC-L.")

    def decode(self, packet: bytes) -> dict:
        """Lee un paquete con las posiciones, signos, etiquetas y escalas del XML."""
        _check(type(packet) is bytes and len(packet) == _BYTES, "Tamaño de paquete incorrecto.")
        word = int.from_bytes(packet, "big")
        values = {field.name: field.value(word) for field in self.fields}
        _check(
            all(values.pop(k) == v for k, v in _FIXED.items()), "Cabecera o perfil de TM inválido."
        )
        _check(values.pop("crc") == crc_hqx(packet[:-2], 0xFFFF), "CRC incorrecto.")
        _check(
            values["seq"] > 0 and values.pop("count") == values["seq"] % 16384, "Contador inválido."
        )
        _check(
            values["t"] <= 2592000 and values["utc"] == 1797087600000 + 1000 * values["t"],
            "UTC incompatible con el tiempo de misión.",
        )
        return values


def _line(obj):
    return (encode(obj) + "\n").encode("utf-8")


def _compare(folder, archive_id):
    profile = PerfilXTCE()
    _check(
        isinstance(archive_id, str) and re.fullmatch("[0-9a-f]{32}", archive_id),
        "Identificador inválido.",
    )
    digests = {_BINARY: hashlib.sha256(), _REFERENCE: hashlib.sha256()}
    count = pairs = 0
    first = last = None
    with (folder / _BINARY).open("rb") as binary, (folder / _REFERENCE).open("rb") as rows:
        while packet := binary.read(_BYTES):
            count += 1
            tm = profile.decode(packet)
            line = rows.readline(4096)
            _check(line.endswith(b"\n"), f"Falta la referencia completa de TM {count}.")
            try:
                expected = json.loads(line)
                _check(_line(expected) == line, "Referencia JSONL no canónica.")
            except ValueError as exc:
                raise IntegrityFault(f"JSON inválido en TM {count}.") from exc
            _check(
                tm == expected and all(type(tm[k]) is type(expected[k]) for k in tm),
                f"El lector XTCE difiere de SOC-L en TM {count}.",
            )
            _check(
                tm["seq"] == count and (last is None or tm["utc"] >= last),
                "Secuencia o tiempo discontinuo.",
            )
            if first is None:
                first = tm["utc"]
            pairs += int(last == tm["utc"])
            last = tm["utc"]
            digests[_BINARY].update(packet)
            digests[_REFERENCE].update(line)
        _check(count and not rows.read(1), "Lote vacío o referencias sobrantes.")
        files = {
            name: {"bytes": stream.tell(), "sha256": digests[name].hexdigest()}
            for name, stream in ((_BINARY, binary), (_REFERENCE, rows))
        }
    return dict(
        schema="socl.tm.v1",
        exercise=True,
        archive_id=archive_id,
        apid=42,
        packet_size=_BYTES,
        tm_count=count,
        first_seq=1,
        last_seq=count,
        first_utc=first,
        last_utc=last,
        same_utc_pairs=pairs,
        xtce_sha256=profile.sha256,
        files=files,
    )


def verificar_lote(destino: Path) -> dict:
    """Vuelve a leer el lote sin consultar el archivo de misión ni el códec del emisor."""
    with (destino / _MANIFEST).open("rb") as source:
        line = source.read(4096)
        _check(not source.read(1), "Manifiesto demasiado grande.")
    try:
        archive_id = json.loads(line)["archive_id"]
    except (ValueError, KeyError, TypeError) as exc:
        raise IntegrityFault("Manifiesto de TM inválido.") from exc
    manifest = _compare(destino, archive_id)
    _check(_line(manifest) == line, "El lote o el diccionario difieren del manifiesto.")
    return manifest


def _write(archive, stage):
    from .paquete import encode_tm

    archive.verify()
    state = archive.read()
    total = state["heads"]["tm"][0]
    _check(total and state.get("tm"), "La misión no tiene telemetría.")
    count = 0
    with (stage / _BINARY).open("xb") as binary, (stage / _REFERENCE).open("xb") as rows:
        for (body,) in archive.db.execute("SELECT body FROM tm ORDER BY seq"):
            count += 1
            tm = json.loads(body)
            if count == total:
                _check(tm == state["tm"], "La última TM no coincide con el estado.")
            modular = "trace" in tm
            trace = tm.pop("trace", None)
            try:
                raw = encode_tm(tm)
            except ValueError as exc:
                raise IntegrityFault(f"TM {count} incompatible con el perfil.") from exc
            if modular:
                _check(
                    isinstance(trace, dict)
                    and trace.get("packet_sha256") == hashlib.sha256(raw).hexdigest(),
                    f"Huella modular incorrecta en TM {count}.",
                )
            binary.write(raw)
            rows.write(_line(tm))
        _check(count == total, "La cantidad de TM difiere del archivo.")
        for stream in (binary, rows):
            stream.flush()
            os.fsync(stream.fileno())


def exportar_tm(archive: Archive, destino: Path, escenario: str) -> dict:
    """Requiere una ruta local validada y bloqueo exclusivo de la misión por el iniciador."""
    if os.path.lexists(destino):
        raise FileExistsError(f"El lote ya existe. Elegí otro nombre. {destino}")
    destino.parent.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(dir=destino.parent, prefix=".socl-tm-") as tmp:
        stage = Path(tmp) / "lote"
        stage.mkdir()
        with archive.lock:
            if archive.db.in_transaction:
                raise sqlite3.OperationalError("La misión tiene una transacción abierta.")
            with archive.db:
                archive.db.execute("BEGIN")
                _write(archive, stage)
                archive_id = archive_ref(archive, escenario)
        manifest = _compare(stage, archive_id)
        with (stage / _MANIFEST).open("xb") as target:
            target.write(_line(manifest))
            target.flush()
            os.fsync(target.fileno())
        stage.rename(destino)
    return manifest
