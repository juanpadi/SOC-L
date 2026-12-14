"""Perfil, lecturas y límites de exposición. No se inicia Java ni se abren sockets."""

import struct
import unittest
import xml.etree.ElementTree as ET
from binascii import crc_hqx
from copy import deepcopy
from pathlib import Path
from unittest.mock import patch

from flask import Flask

from integraciones.ingenieria import analizar, decode_tm, encode_tm, registrar, web, xmldb
from integraciones.ingenieria.ensayo import TMP, termico
from integraciones.ingenieria.perfil import CHANNELS, LIMIT, SIZE
from socl.avanzado.diccionario import PARAMETROS
from tests.temporales import TemporaryDirectory


class EngineeringTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.rows = termico()

    def test_wire_header_offsets_and_wrap(self):
        for seq in (1, 16383, 16384, 16385, 2**31 - 1):
            row = {**self.rows[0], "seq": seq}
            raw = encode_tm(row)
            self.assertEqual(decode_tm(raw), row)
            self.assertEqual(raw[:6], struct.pack(">HHH", 43, 49152 + seq % 16384, len(raw) - 7))
            self.assertEqual(
                raw[6:35], struct.pack(">IQQQB", seq, row["utc"], row["received"], row["wall"], 6)
            )
            self.assertEqual(crc_hqx(raw, 65535), 0)

    def test_xtce_all_offsets_labels_quality_and_binary_values(self):
        model = ET.fromstring(xmldb())
        self.assertIsNone(model.find(".//{*}CommandMetaData"))
        params = {
            p.attrib["name"]: p.attrib["parameterTypeRef"] for p in model.findall(".//{*}Parameter")
        }
        self.assertEqual(set(CHANNELS), set(PARAMETROS))
        self.assertEqual(len(params), 14 + 2 * len(PARAMETROS))
        types = {p.attrib["name"]: p for p in model.find(".//{*}ParameterTypeSet")}
        offsets = {
            p.attrib["parameterRef"]: int(p.find(".//{*}FixedValue").text)
            for p in model.findall(".//{*}ParameterRefEntry")
        }
        self.assertEqual(list(offsets), list(params))
        self.assertEqual(offsets["crc"] + 16, SIZE * 8)
        row = self.rows[16]
        raw = encode_tm(row)
        for k, spec in PARAMETROS.items():
            with self.subTest(k=k):
                field = types[params[k]]
                self.assertEqual(field.findtext(".//{*}Unit", default=""), spec["unit"])
                fmt = {"float": ">d", "int": ">q", "enum": ">B", "bool": ">B"}[spec["kind"]]
                (num,) = struct.unpack_from(fmt, raw, offsets[k] // 8)
                if spec["kind"] == "enum":
                    values = field.findall(".//{*}Enumeration")
                    self.assertEqual([v.attrib["label"] for v in values], spec["choices"])
                    num = values[num].attrib["label"]
                self.assertEqual(num, row["values"][k])
                quality = raw[offsets["Q_" + k] // 8]
                self.assertEqual(
                    ("GOOD", "SUSPECT", "INVALID")[quality], row["quality"].get(k, "GOOD")
                )
        limits = types[params["TCS_BAT_A"]].find(".//{*}WarningRange")
        self.assertEqual(float(limits.attrib["maxInclusive"]), 42)

    def test_remade_crc_does_not_validate_other_profile(self):
        raw = encode_tm(self.rows[0])
        for index in (0, 1, 2, 3, 4, 5, 9, 34, 35, 38, -3):
            body = bytearray(raw[:-2])
            body[index if index >= 0 else -1] ^= 255
            data = bytes(body) + crc_hqx(body, 65535).to_bytes(2, "big")
            with self.subTest(index=index), self.assertRaises(ValueError):
                decode_tm(data)
        for invalid in (raw[:-1], raw + b"\x00", raw[:-2] + bytes([raw[-2] ^ 1, raw[-1]])):
            with self.assertRaises(ValueError):
                decode_tm(invalid)

    def test_canonical_records_and_exceptional_values(self):
        row = self.rows[0]
        for key, value in [
            ("seq", True),
            ("seq", 0),
            ("seq", 2**31),
            ("wall", 0),
            ("received", row["utc"] - 1),
            ("utc", 2**63),
            ("quality", {"TCS_BAT_A": "GOOD"}),
            ("quality", {"OTHER": "SUSPECT"}),
            ("extra", "instructor"),
            ("values", {}),
        ]:
            with self.subTest(k=key, v=value), self.assertRaises(ValueError):
                encode_tm({**row, key: value})
        for k, value in [
            ("TCS_BAT_A", float("nan")),
            ("TCS_BAT_A", float("inf")),
            ("TCS_BAT_A", None),
            ("TCS_BAT_ISO", 1),
            ("OBC_MODE", "OTHER"),
            ("OBC_FREE", True),
            ("OBC_FREE", 2**53),
        ]:
            with self.subTest(k=k), self.assertRaises(ValueError):
                encode_tm({**row, "values": {**row["values"], k: value}})
        for r in self.rows:
            self.assertEqual(decode_tm(encode_tm(r)), r)

    def test_gaps_conflicts_replays_delay_and_age_do_not_edit_history(self):
        one, two, _, four = self.rows[:4]
        late = {**two, "received": two["utc"] + 5001}
        repeated = {**one, "wall": one["wall"] + 100}
        conflict = {**one, "quality": {"TCS_BAT_A": "SUSPECT"}}
        rows = [one, four, late, repeated, conflict]
        before = deepcopy(rows)
        status = analizar(rows, now=four["utc"] + 15001)
        for key in ("missing", "late", "out_of_order", "duplicates", "conflicts", "suspect"):
            self.assertEqual(status[key], 1, key)
        self.assertEqual(status["stale"], len(PARAMETROS))
        self.assertEqual(rows, before)
        self.assertEqual(analizar(rows, now=four["utc"] + 15000)["stale"], 0)
        same = [one, {**one, "seq": two["seq"]}]
        self.assertEqual(analizar(same)["distinct"], 2)
        with self.assertRaises(ValueError):
            analizar([one] * (LIMIT + 1))

    def setUp(self):
        self.fixture = dict(run="a", now=self.rows[-1]["received"], rows=self.rows[:2])
        app = Flask(__name__)
        registrar(app, lambda: self.fixture)
        self.client = app.test_client()

    def test_cursor_does_not_hide_intermediate_samples_or_new_run(self):
        url = "/api/ingenieria/datos"
        start = self.client.get(url).json
        self.assertIn("EPS_LOAD", start["parameters"])
        params = dict(desde=2, cursor=start["cursor"])
        self.fixture["rows"] = self.rows[:10]
        change = self.client.get(url, query_string=params).json
        self.assertTrue(change["append"])
        self.assertEqual(change["rows"], self.rows[2:10])
        self.fixture["run"] = "b"
        reset = self.client.get(url, query_string=params).json
        self.assertFalse(reset["append"])
        self.assertEqual(reset["rows"], self.rows[:10])

    def test_read_only_endpoints_and_unavailable_java(self):
        url = "/api/ingenieria/"
        self.assertEqual(self.client.get(url + "estado").json["packets"], 2)
        self.assertEqual(self.client.get(url + "xtce").data, xmldb())
        self.assertEqual(
            self.client.get(url + "binario").data, b"".join(map(encode_tm, self.rows[:2]))
        )
        with patch.object(web, "yamcs", side_effect=RuntimeError("private")) as call:
            self.assertEqual(self.client.post(url + "yamcs").status_code, 405)
            self.assertEqual(self.client.head(url + "yamcs").status_code, 403)
            self.assertEqual(
                self.client.get(
                    url + "yamcs", headers={"Sec-Fetch-Site": "cross-site"}
                ).status_code,
                403,
            )
            call.assert_not_called()
            failure = self.client.get(url + "yamcs")
            self.assertEqual(failure.status_code, 503)
            self.assertNotIn("private", failure.get_data(as_text=True))
            self.fixture["rows"] = []
            self.assertEqual(self.client.get(url + "yamcs").status_code, 409)
            self.assertEqual(self.client.get(url + "binario").status_code, 409)
            self.fixture["rows"] = [self.rows[0], {**self.rows[1], "seq": 1}]
            self.assertEqual(self.client.get(url + "yamcs").status_code, 409)
            call.assert_called_once()

    def test_brand_layouts_are_allowlisted(self):
        url = "/api/ingenieria/estilo/"
        with TemporaryDirectory(dir=TMP) as folder:
            ui = Path(folder) / "ui"
            (ui / "brand").mkdir(parents=True)
            (ui.parent / "static").mkdir()
            with patch.object(web, "UI", ui):
                for name, old in (
                    ("socl.svg", ui / "socl.svg"),
                    ("austral.svg", ui.parent / "static/mark.svg"),
                ):
                    old.write_bytes(b"base")
                    with self.client.get(url + name) as response:
                        self.assertEqual(response.data, b"base")
                    (ui / "brand" / name).write_bytes(b"brand")
                    with self.client.get(url + name) as response:
                        self.assertEqual(response.data, b"brand")
                self.assertEqual(self.client.get(url + "diccionario.py").status_code, 404)
