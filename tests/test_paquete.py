"""Perfil experimental SOCL. Vectores en memoria sin servidores, ficheros ni reloj."""

import unittest

from socl.paquete import APID, PACKET_SIZE, PacketError, decode_tm, encode_tm

# TM 31 obtenida del escenario sintético de referencia en T+60 s.
TM31 = {
    "seq": 31,
    "utc": 1_797_087_660_000,
    "t": 60,
    "station": "COR",
    "mode": "NOMINAL",
    "heater": False,
    "sunlit": True,
    "solar": 46.0,
    "load": 24.0,
    "battery": 76.3931,
    "voltage": 15.6189,
    "temp": 27.454,
    "lat": -35.18836,
    "lon": -65.20667,
    "alt_km": 562.05434,
    "speed_kms": 7.58049,
    "el": 49.3756,
    "az": 192.3013,
    "range_km": 719.0978,
}

# Palabras hexadecimales preparadas por separado a partir del contrato de octetos.
VECTOR = bytes.fromhex(
    "002a c01f 0045 0000001f 000001a26ac587e0 0000003c 01 01 00 02 "
    "0000002e 00000018 000ba81b 0002621d 00006b3e ffca4e8c ff9c80a5 "
    "0359a07a 000b9121 000788bc 001d57c5 006db9c2 e208"
)


def _checksum(body):
    """Cálculo bit a bit independiente de binascii y del codificador probado."""
    crc = 0xFFFF
    for octet in body:
        crc ^= octet << 8
        for _ in range(8):
            crc = ((crc << 1) ^ (0x1021 if crc & 0x8000 else 0)) & 0xFFFF
    return crc.to_bytes(2, "big")


def _patched(offset, data):
    # Recalcular el CRC para desafiar los controles de formato de manera independiente.
    body = VECTOR[:offset] + data + VECTOR[offset + len(data) : -2]
    return body + _checksum(body)


class PacketTests(unittest.TestCase):
    def test_known_packet_and_crc(self):
        self.assertEqual((APID, PACKET_SIZE), (42, 76))
        self.assertEqual(_checksum(b"123456789"), bytes.fromhex("29b1"))
        self.assertEqual(_checksum(VECTOR[:-2]), VECTOR[-2:])
        original = TM31.copy()
        self.assertEqual(encode_tm(original), VECTOR)
        self.assertEqual(original, TM31)
        self.assertEqual(decode_tm(VECTOR), TM31)

    def test_same_timestamp_and_count_rollover(self):
        for seq, control in (
            (16383, "ffff"),
            (16384, "c000"),
            (16385, "c001"),
            (2**32 - 1, "ffff"),
        ):
            with self.subTest(seq=seq):
                tm = TM31 | {"seq": seq}
                packet = encode_tm(tm)
                self.assertEqual(packet[2:4].hex(), control)
                self.assertEqual(decode_tm(packet), tm)

    def test_boundaries_alarms_and_station_mapping(self):
        for station, code in (("COR", 1), ("USH", 2), ("CAN", 3)):
            for t in (0, 30 * 86400):
                with self.subTest(station=station, t=t):
                    tm = dict(
                        TM31,
                        seq=1,
                        t=t,
                        utc=1_797_087_600_000 + t * 1000,
                        station=station,
                        mode="SAFE",
                        heater=True,
                        sunlit=False,
                        solar=0.0,
                        load=54.0,
                        battery=0.0,
                        el=10.0,
                        lat=-90.0,
                        lon=180.0,
                        az=360.0,
                        temp=-11.125,
                    )
                    packet = encode_tm(tm)
                    self.assertEqual(packet[23:26], bytes([code, 1, 1]))
                    self.assertEqual(decode_tm(packet), tm)
                    hot = dict(tm, sunlit=True, solar=46.0, battery=100.0, temp=45.001, el=90.0)
                    self.assertEqual(decode_tm(encode_tm(hot)), hot)

    def test_reject_incomplete_or_augmented_objects(self):
        for invalid in (None, [], {}, TM31 | {"trace": {}}, TM31 | {"other": "unknown"}):
            with self.assertRaises(PacketError):
                encode_tm(invalid)
        for field in TM31:
            partial = TM31.copy()
            del partial[field]
            with self.subTest(field=field), self.assertRaises(PacketError):
                encode_tm(partial)

    def test_reject_invalid_inputs_without_truncation_or_coercion(self):
        bad = {
            "seq": (True, 0, -1, 1.0, 2**32),
            "utc": (TM31["utc"] + 1, float(TM31["utc"]), "2026-12-12"),
            "t": (True, 60.0, -1, 30 * 86400 + 1),
            "station": ("", "cor", "XYZ", []),
            "mode": ("safe", 1, None),
            "heater": (1, None),
            "sunlit": (0, "true"),
            "solar": (-1, 101, 1.5),
            "load": (-1, 101, True),
            "battery": (-0.0001, 100.0001, 0.00001, float("nan")),
            "voltage": (-1, 20.0001, "15.5"),
            "temp": (-101, 151, 1.0001, float("inf"), float("-inf"), 10**500),
            "lat": (-90.00001, 90.00001),
            "lon": (-180.00001, 180.00001),
            "alt_km": (0, 2001),
            "speed_kms": (0, 21),
            "el": (9.9999, 90.0001),
            "az": (-0.0001, 360.0001),
            "range_km": (0, 10001),
        }
        for field, values in bad.items():
            for value in values:
                with self.subTest(field=field, value=value), self.assertRaises(PacketError):
                    encode_tm(TM31 | {field: value})

    def test_reject_non_bytes_truncation_and_trailing_content(self):
        for packet in (None, bytearray(VECTOR), VECTOR.hex(), VECTOR + b"\0", VECTOR * 2):
            with self.assertRaises(PacketError):
                decode_tm(packet)
        for size in range(len(VECTOR)):
            with self.subTest(size=size), self.assertRaises(PacketError):
                decode_tm(VECTOR[:size])

    def test_reject_every_single_bit_flip(self):
        for bit in range(len(VECTOR) * 8):
            packet = bytearray(VECTOR)
            packet[bit // 8] ^= 1 << (bit % 8)
            with self.subTest(bit=bit), self.assertRaises(PacketError):
                decode_tm(bytes(packet))

    def test_reject_wrong_primary_fields_even_with_valid_crc(self):
        cases = {
            0: ("202a", "102a", "082a", "002b", "07ff"),
            2: ("001f", "401f", "801f", "c020"),
            4: ("0000", "0044", "0046", "ffff"),
        }
        for offset, words in cases.items():
            for word in words:
                with self.subTest(offset=offset, word=word), self.assertRaises(PacketError):
                    decode_tm(_patched(offset, bytes.fromhex(word)))

    def test_reject_invalid_profile_even_with_valid_crc(self):
        # Contador coherente con seq = 0, valor reservado en el archivo de SOCL.
        with self.assertRaises(PacketError):
            decode_tm(_patched(2, bytes.fromhex("c000 0045 00000000")))
        # La marca UTC coincide con t, pero se excedió el horizonte de 30 días.
        late = 30 * 86400 + 1
        utc = 1_797_087_600_000 + 1000 * late
        with self.assertRaises(PacketError):
            decode_tm(_patched(10, utc.to_bytes(8, "big") + late.to_bytes(4, "big")))
        cases = {
            17: (0xE1,),  # UTC desplazada un milisegundo.
            21: (61,),  # Tiempo y UTC incompatibles.
            22: (0, 2),  # Revisión.
            23: (0, 4),  # Estación.
            24: (2,),  # Modo.
            25: (4, 128),  # Bits reservados.
            34: (1,),  # Batería imposible.
            46: (1,),  # Latitud imposible.
            62: (255,),  # Elevación negativa.
        }
        for offset, values in cases.items():
            for value in values:
                with self.subTest(offset=offset, value=value), self.assertRaises(PacketError):
                    decode_tm(_patched(offset, bytes([value])))
