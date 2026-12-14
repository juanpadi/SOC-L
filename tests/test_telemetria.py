"""Exportación y contraste offline del lote con el diccionario XTCE."""

import hashlib
import json
import sqlite3
import unittest
from contextlib import closing
from pathlib import Path
from unittest.mock import patch

from socl.archive import Archive, IntegrityFault
from socl.mission import Mission
from socl.paquete import encode_tm
from socl.telemetria import XTCE, PerfilXTCE, exportar_tm, verificar_lote
from socl.ubicacion import en_unidad_local
from tests.temporales import TemporaryDirectory
from tests.test_paquete import TM31, VECTOR
from tests.test_referencia import REFERENCE, TMP, checkpoints


class TelemetryTests(unittest.TestCase):
    def setUp(self):
        self.assertTrue(en_unidad_local(TMP))
        TMP.mkdir(parents=True, exist_ok=True)
        self.root = Path(self.enterContext(TemporaryDirectory(dir=TMP)))
        self.output = self.root / "lotes" / "ejercicio"

    def archive(self):
        return self.enterContext(closing(Archive(self.root / "mission")))

    def test_reader_matches_reference_without_sender(self):
        with (
            patch("socl.paquete.encode_tm", side_effect=AssertionError),
            patch("socl.paquete.decode_tm", side_effect=AssertionError),
        ):
            profile = PerfilXTCE()
            self.assertEqual(profile.decode(VECTOR), TM31)
            self.assertEqual(len(profile.fields), 29)
            self.assertEqual(sum(field.width for field in profile.fields), 608)
            self.assertEqual(profile.units["utc"], "ms")
            self.assertEqual(profile.units["temp"], "degC")
            self.assertEqual(profile.units["speed_kms"], "km/s")
            self.assertEqual(len(profile.units), 14)
            self.assertIs(profile.decode(VECTOR)["sunlit"], True)
            self.assertIs(profile.decode(VECTOR)["heater"], False)

    def test_reader_interprets_the_xml_and_rejects_unknown_structures(self):
        copy = self.root / "prueba.xml"
        source = XTCE.read_text(encoding="utf8")
        changed = source.replace('coefficient="0.001"', 'coefficient="0.0001"')
        changed = changed.replace('label="COR"', 'label="OTRA"')
        copy.write_text(changed, encoding="utf8")
        result = PerfilXTCE(copy).decode(VECTOR)
        self.assertEqual((result["station"], result["temp"]), ("OTRA", 2.7454))
        for old, new in (
            ("<FixedValue>3</FixedValue>", "<FixedValue>4</FixedValue>"),
            ("<FixedValue>3</FixedValue>", "<FixedValue>2</FixedValue>"),
            ('parameterRef="lat"', 'parameterRef="lon"'),
            ("containerStart", "previousEntry"),
            ("<Unit>degC</Unit>", "<Unit>K</Unit>"),
            ('encoding="twosComplement"', 'encoding="unsigned"'),
            ('exponent="1"', 'exponent="2"'),
            ('name="TM"', 'name="Otro"'),
            ("</SpaceSystem>", "<CommandMetaData/></SpaceSystem>"),
        ):
            with self.subTest(old=old, new=new):
                self.assertIn(old, source)
                copy.write_text(source.replace(old, new, 1), encoding="utf8")
                with self.assertRaises(IntegrityFault):
                    PerfilXTCE(copy)

    def test_reader_wraparound_extremes_and_packet_damage(self):
        profile = PerfilXTCE()
        for seq in (16383, 16384, 16385, 2**32 - 1):
            tm = dict(TM31, seq=seq, station="CAN", mode="SAFE", heater=True, temp=-9.001)
            self.assertEqual(profile.decode(encode_tm(tm)), tm)
        for packet in (VECTOR[:-1], VECTOR + b"!", b"\x10" + VECTOR[1:], VECTOR[:-2] + b"\0\0"):
            with self.assertRaises(IntegrityFault):
                profile.decode(packet)

    def test_modular_round_trip_and_reproducible_files(self):
        with closing(Mission(Archive(self.root / "mission"), modular=True)) as mission:
            self.assertEqual(list(checkpoints(mission)), REFERENCE)
            run_id = mission.run_id
        with closing(Archive(self.root / "mission")) as archive:
            before = archive.read()
            manifest = exportar_tm(archive, self.output, "etapa3")
            repeat = self.root / "repetido"
            self.assertEqual(exportar_tm(archive, repeat, "etapa3"), manifest)
            self.assertEqual(archive.read(), before)
            with self.assertRaises(FileExistsError):
                exportar_tm(archive, self.output, "etapa3")
        self.assertEqual(verificar_lote(self.output), manifest)
        self.assertEqual(manifest["tm_count"], 180)
        self.assertEqual(manifest["same_utc_pairs"], 3)
        self.assertEqual(manifest["xtce_sha256"], hashlib.sha256(XTCE.read_bytes()).hexdigest())
        names = {"manifiesto.json", "telemetria.bin", "referencia.jsonl"}
        self.assertEqual({p.name for p in self.output.iterdir()}, names)
        for name in names:
            content = (self.output / name).read_bytes()
            self.assertEqual(content, (repeat / name).read_bytes())
            self.assertNotIn(run_id.encode(), content)
        packet_data = (self.output / "telemetria.bin").read_bytes()
        self.assertEqual(len(packet_data), 76 * 180)
        self.assertEqual(packet_data[30 * 76 : 31 * 76], VECTOR)
        self.assertEqual(
            hashlib.sha256(packet_data).hexdigest(),
            "ea15fbdff0a6e694108851b11e08dccd9dfb0e2c8b700c50cc35573d8f1e652d",
        )
        rows = [
            json.loads(line)
            for line in (self.output / "referencia.jsonl").read_bytes().splitlines()
        ]
        self.assertTrue(all(row.keys() == TM31.keys() for row in rows))
        self.assertEqual([row["seq"] for row in rows], list(range(1, 181)))
        pairs = [
            (left["seq"], right["seq"])
            for left, right in zip(rows[:-1], rows[1:], strict=True)
            if left["utc"] == right["utc"]
        ]
        self.assertEqual(pairs, [(31, 32), (62, 63), (93, 94)])
        self.assertEqual([row["mode"] for row in rows[92:94]], ["SAFE", "NOMINAL"])
        self.assertEqual(rows[-1]["station"], "USH")

    def test_no_export_of_empty_uncommitted_or_modified_archive(self):
        archive = self.archive()
        with self.assertRaises(IntegrityFault):
            exportar_tm(archive, self.output, "prueba")
        with archive.transaction() as state:
            with self.assertRaises(sqlite3.OperationalError):
                exportar_tm(archive, self.output, "prueba")
            state["tm"] = TM31.copy()
            archive.append(state, "tm", state["tm"])
        with archive.db:
            archive.db.execute("UPDATE tm SET body='{}'")
        with self.assertRaises(IntegrityFault):
            exportar_tm(archive, self.output, "prueba")
        self.assertEqual(list(self.output.parent.iterdir()), [])

    def test_reject_invalid_modular_packet_digest_without_publishing(self):
        archive = self.archive()
        with archive.transaction() as state:
            state["tm"] = dict(TM31, trace={"packet_sha256": "0" * 64})
            archive.append(state, "tm", state["tm"])
        archive.verify()
        with self.assertRaisesRegex(IntegrityFault, "Huella modular"):
            exportar_tm(archive, self.output, "prueba")
        self.assertFalse(self.output.exists())

    def test_legacy_export_and_detect_damaged_files(self):
        with closing(Mission(Archive(self.root / "mission"))) as mission:
            manifest = exportar_tm(mission.store, self.output, "prueba")
        self.assertEqual(manifest["tm_count"], 31)
        self.assertEqual(manifest["same_utc_pairs"], 0)
        for name, mutate in (
            ("telemetria.bin", lambda b: b[:-1]),
            ("telemetria.bin", lambda b: b[76:152] + b[76:]),
            ("referencia.jsonl", lambda b: b.replace(b'"COR"', b'"CAN"', 1)),
            ("referencia.jsonl", lambda b: b + b"{}\n"),
            ("referencia.jsonl", lambda b: b[:-1]),
            ("manifiesto.json", lambda b: b.replace(b'"tm_count":31', b'"tm_count":32')),
        ):
            with self.subTest(name=name):
                path = self.output / name
                data = path.read_bytes()
                path.write_bytes(mutate(data))
                with self.assertRaises(IntegrityFault):
                    verificar_lote(self.output)
                path.write_bytes(data)
        self.assertEqual(verificar_lote(self.output), manifest)
