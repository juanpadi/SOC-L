"""Referencia de Meridiano, medida antes de separar procesos en 47eb61c."""

import hashlib
import unittest
from contextlib import closing
from pathlib import Path

from socl.archive import Archive, encode
from socl.mission import Mission
from tests.temporales import TemporaryDirectory

TMP = Path(__file__).resolve().parents[1] / ".local" / "tmp"
REFERENCE = [
    (60, 31, "COR", "9a1a24cf5cf86d353a1819cbb1c5dc7424f6c84467cc957024ecccb409b4023d"),
    (180, 94, "COR", "edeac5b04faa51068696e67a778cbe44902854acfd2755797dc0cd4fe61303d9"),
    (360, 179, None, "51e111805adc48d98c7348fe9fcfa3a682dff3d4057dd5825bf635b910723088"),
    (5228, 180, "USH", "1e30c2f30237ba934b3fcaaac2bfa77beb2de7aaf2f37414fce71046fa97bbaf"),
]


def checkpoints(mission):
    def measure():
        state = mission.store.read()
        samples = mission.store.rows("tm", 1000)[::-1]
        for sample in samples:
            sample.pop("trace", None)
        digest = hashlib.sha256(encode(samples).encode()).hexdigest()
        return state["t"], len(samples), state["link"], digest

    rev = 0
    yield measure()
    for action in ("HEATER_FAULT", "STEP60", "ACK", "ISOLATE", "STEP60", "NOMINAL"):
        rev = mission.action("turno", "operador", action, rev)
    yield measure()
    for _ in range(3):
        rev = mission.action("turno", "operador", "STEP60", rev)
    yield measure()
    mission.action("turno", "operador", "NEXT_PASS", rev)
    yield measure()


class ReferenceTests(unittest.TestCase):
    def test_meridiano(self):
        TMP.mkdir(parents=True, exist_ok=True)
        with TemporaryDirectory(dir=TMP) as temp, closing(Mission(Archive(Path(temp)))) as mission:
            self.assertEqual(list(checkpoints(mission)), REFERENCE)
