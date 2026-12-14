"""ÑANDÚ-1 · Paquete experimental de TM en memoria. Perfil en docs/etapa2/ccsds-yamcs.md."""

from binascii import crc_hqx
from struct import Struct

APID = 42
_COUNT_MASK = 0x3FFF
_UNSEGMENTED = 0xC000
_PROFILE = 1
_EPOCH_MS = 1_797_087_600_000  # 2026-12-12T15:00:00Z, fijo para esta revisión del perfil.
_STATIONS = ("COR", "USH", "CAN")
_MODES = ("NOMINAL", "SAFE")

# Orden en los datos de usuario, factor de punto fijo y límites en unidades de ingeniería.
_CHANNELS = (
    ("solar", 1, 0, 100),
    ("load", 1, 0, 100),
    ("battery", 10_000, 0, 100),
    ("voltage", 10_000, 0, 20),
    ("temp", 1_000, -100, 150),
    ("lat", 100_000, -90, 90),
    ("lon", 100_000, -180, 180),
    ("alt_km", 100_000, 0.00001, 2_000),
    ("speed_kms", 100_000, 0.00001, 20),
    ("el", 10_000, 10, 90),
    ("az", 10_000, 0, 360),  # El redondeo de una lectura cercana al norte puede dar 360.
    ("range_km", 10_000, 0.0001, 10_000),
)
_FIELDS = {"seq", "utc", "t", "station", "mode", "heater", "sunlit"} | {
    name for name, *_ in _CHANNELS
}
_HEADER = Struct(">HHH")
_SAMPLE = Struct(">IQI4B12i")
_CRC = Struct(">H")
PACKET_SIZE = _HEADER.size + _SAMPLE.size + _CRC.size
_LENGTH = PACKET_SIZE - _HEADER.size - 1


class PacketError(ValueError):
    """El objeto o los octetos no representan una muestra de este perfil."""


def _validate(tm: dict) -> list[int]:
    if type(tm) is not dict or tm.keys() != _FIELDS:
        raise PacketError("Se requiere una muestra completa y sin campos adicionales.")
    if type(tm["seq"]) is not int or not 1 <= tm["seq"] <= 0xFFFFFFFF:
        raise PacketError("Secuencia de archivo fuera de rango.")
    if type(tm["t"]) is not int or not 0 <= tm["t"] <= 30 * 86400:
        raise PacketError("Tiempo fuera del escenario.")
    if type(tm["utc"]) is not int or tm["utc"] != _EPOCH_MS + 1000 * tm["t"]:
        raise PacketError("UTC incompatible con el instante simulado.")
    if type(tm["station"]) is not str or tm["station"] not in _STATIONS:
        raise PacketError("Estación desconocida.")
    if type(tm["mode"]) is not str or tm["mode"] not in _MODES:
        raise PacketError("Modo desconocido.")
    if type(tm["heater"]) is not bool or type(tm["sunlit"]) is not bool:
        raise PacketError("Se esperan indicadores booleanos.")
    scaled = []
    for name, scale, low, high in _CHANNELS:
        value = tm[name]
        # La comparación acotada también excluye infinitos y NaN antes de multiplicar.
        if type(value) not in (int, float) or not low <= value <= high:
            raise PacketError(f"Valor fuera de rango en {name}.")
        integer = round(value * scale)
        if integer / scale != value:
            raise PacketError(f"Precisión incompatible en {name}.")
        scaled.append(integer)
    return scaled


def encode_tm(tm: dict) -> bytes:
    """Codifica una TM completa con seq ya asignada, sin modificarla ni agregar metadatos."""
    scaled = _validate(tm)
    control = _UNSEGMENTED | (tm["seq"] & _COUNT_MASK)
    header = _HEADER.pack(APID, control, _LENGTH)
    sample = _SAMPLE.pack(
        tm["seq"],
        tm["utc"],
        tm["t"],
        _PROFILE,
        _STATIONS.index(tm["station"]) + 1,
        _MODES.index(tm["mode"]),
        int(tm["heater"]) | (int(tm["sunlit"]) << 1),
        *scaled,
    )
    body = header + sample
    return body + _CRC.pack(crc_hqx(body, 0xFFFF))


def decode_tm(packet: bytes) -> dict:
    """Valida exactamente un paquete del APID local y devuelve una muestra independiente."""
    if type(packet) is not bytes or len(packet) != PACKET_SIZE:
        raise PacketError(f"Se esperaban exactamente {PACKET_SIZE} octetos.")
    identity, control, length = _HEADER.unpack_from(packet)
    # Los bits de versión, tipo y cabecera secundaria deben ser todos cero.
    if identity != APID:
        raise PacketError("Identificación de paquete ajena al perfil de TM.")
    if control & _UNSEGMENTED != _UNSEGMENTED:
        raise PacketError("No se admiten segmentos.")
    if length != _LENGTH:
        raise PacketError("Longitud de datos incompatible.")
    checksum = _CRC.unpack_from(packet, -_CRC.size)[0]
    if checksum != crc_hqx(packet[: -_CRC.size], 0xFFFF):
        raise PacketError("CRC de la muestra incorrecto.")
    seq, utc, t, profile, station, mode, flags, *scaled = _SAMPLE.unpack_from(packet, _HEADER.size)
    if control & _COUNT_MASK != seq & _COUNT_MASK:
        raise PacketError("Contador y secuencia local incompatibles.")
    if profile != _PROFILE or flags & 0xFC:
        raise PacketError("Revisión o indicadores desconocidos.")
    if not 1 <= station <= len(_STATIONS) or mode >= len(_MODES):
        raise PacketError("Código de estación o modo desconocido.")
    tm = {
        "seq": seq,
        "utc": utc,
        "t": t,
        "station": _STATIONS[station - 1],
        "mode": _MODES[mode],
        "heater": bool(flags & 1),
        "sunlit": bool(flags & 2),
    }
    for (name, scale, _, _), integer in zip(_CHANNELS, scaled, strict=True):
        tm[name] = integer / scale
    _validate(tm)
    return tm
