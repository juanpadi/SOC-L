"""Segregación de responsabilidades y referencias del expediente."""

import unittest
from contextlib import closing
from pathlib import Path

from socl.avanzado.archivo import ROOT, Forbidden, Invalid
from socl.campus.practica import Basic
from socl.campus.programas import choose
from tests.temporales import TemporaryDirectory


class Coordination(unittest.TestCase):
    def setUp(self):
        temp = self.enterContext(TemporaryDirectory(dir=ROOT / ".local/tmp"))
        self.c = self.enterContext(closing(Basic(Path(temp) / "control")))
        self.c.prepare(choose("Operations", "GUARDIA", "Individual", 0, 0))

    def note(self, kind, actor, roles, seat, ref="", proof=""):
        self.c.execute(
            actor,
            roles,
            self.c.store.revision,
            dict(
                action="record",
                field=kind,
                owner="ground",
                seat=seat,
                text="Verificar la continuidad en el próximo pase.",
                ref=ref,
                proof=proof,
            ),
        )

    def test_ack_is_real(self):
        self.note("Solicitud", "a", ["analyst"], "analyst")
        with self.assertRaises(Invalid):
            self.note("Acuse", "a", ["ground", "analyst"], "ground", "R001")
        with self.assertRaises(Forbidden):
            self.note("Acuse", "b", ["controller"], "controller", "R001")
        self.note("Acuse", "b", ["ground"], "ground", "R001")
        with self.assertRaises(Invalid):
            self.note("Acuse", "b", ["ground"], "ground", "R001")
        self.note("Cierre", "b", ["ground"], "ground", "R001")
        records = self.c.view(["observer"])["course"]["records"]
        self.assertTrue(records[0]["resolved"])
        self.assertEqual(
            (records[0]["ack"], records[1]["seat"], records[1]["by"]), ("R002", "ground", "b")
        )

    def test_no_impersonation_or_cross_run_reference(self):
        with self.assertRaises(Forbidden):
            self.note("Mensaje", "a", ["controller"], "ground")
        with self.assertRaises(Invalid):
            self.note("Evidencia", "a", ["controller"], "controller", proof="L001")
        self.assertEqual(self.c.view(["observer"])["course"]["records"], [])
