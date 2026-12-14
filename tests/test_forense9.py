"""Contrato, atribución y estados de error. Piloto con Linux real en test_forense9_real."""

import unittest
from threading import Event
from unittest.mock import Mock, patch

import tests.test_rango8 as aula
from integraciones.tierra import linux_forense as guest
from integraciones.tierra.recepcion import Estacion
from socl.avanzado.archivo import Forbidden, Invalid
from socl.campus.programas import choose
from socl.centro.forense import commands


class Roles(unittest.TestCase):
    def test_permisos_del_caso(self):
        for role in (
            "observer",
            "controller",
            "station",
            "planner",
            "engineer",
            "analyst",
            "security",
            "ground",
            "instructor",
        ):
            with self.subTest(role=role):
                cmds = commands([role], dict(spec=dict(code="CYB-01")))
                self.assertIn("cat " + guest.FILE, cmds)
                self.assertEqual(guest.PRESERVE in cmds, role in ("analyst", "security"))
                self.assertEqual(guest.RESTORE in cmds, role == "ground")
                self.assertFalse(set(guest.SERVICE) & set(cmds))
                outage = commands([role], dict(spec=dict(code="CYB-02")))
                self.assertNotIn(guest.RESTORE, outage)
                self.assertEqual(guest.EDIT in outage, role == "ground")
        self.assertEqual(commands(["extra"], dict(spec=dict(code="CYB-01"))), ())
        for invalid in (["analyst", "observer"], ["analyst", "unknown"], []):
            self.assertFalse(commands(invalid, dict(spec=dict(code="CYB-01"))))

    def test_evaluacion_exige_intervenciones_nativas(self):
        room = aula.Casos()
        room.setUp()
        self.addCleanup(room.doCleanups)
        room.ctrl.prepare(choose("Cyber Range", "CYB-01", "Evaluación", 0, 0))
        available = room.ctrl.view(["analyst"])["course"]["range"]
        self.assertNotIn("repair", dict(available["actions"]))
        self.assertIn(guest.PRESERVE, available["terminal"]["commands"])
        with self.assertRaises(Forbidden):
            room.inspect("repair")

    def test_ed_solo_recibe_la_directiva_de_referencia(self):
        room = aula.Casos()
        room.setUp()
        self.addCleanup(room.doCleanups)
        room.init("CYB-02")
        room.forense = Mock()
        for edit in (
            None,
            [True, "client_max_body_size 2048;"],
            [1, "otro"],
            [2, "client_max_body_size 2048;\n"],
        ):
            with self.subTest(edit=edit), self.assertRaises(Invalid):
                room.act(
                    "range",
                    "ground",
                    operation="terminal",
                    command=guest.EDIT,
                    confirm=True,
                    edit=edit,
                )
        room.forense.assert_not_called()

    def test_argv_cerrado_y_confirmacion_estricta(self):
        console = object.__new__(guest.Console)
        for args in (
            {"command": "cat /mnt"},
            {"command": ["cat", guest.FILE]},
            {"command": "cat " + guest.FILE + " | grep registro"},
            {"command": guest.PRESERVE, "confirm": 1},
            {"command": guest.RESTORE, "confirm": "true"},
            {"command": "id", "edit": [1, "cambio"]},
        ):
            with self.subTest(args=args), self.assertRaises(PermissionError):
                console.execute({"actor": "p-analista", **args})

    def test_cancelacion_y_guardias(self):
        c = Mock()
        station = Estacion(c, Mock(), False)
        station._cyber = True
        with self.assertRaises(PermissionError):
            station.forense("p-lector", "id")
        with self.assertRaises(PermissionError):
            station.directorio({})
        station._professional = True
        with self.assertRaises(PermissionError):
            station.identidad("estado")
        stop = Event()
        stop.set()
        with self.assertRaises(RuntimeError):
            station.preparar_wazuh(stop)
        station._done.set()
        with self.assertRaises(PermissionError):
            station.fuente()
        c.call.assert_not_called()


class Archivo(unittest.TestCase):
    def setUp(self):
        room = aula.Casos()
        room.setUp()
        self.addCleanup(room.doCleanups)
        self.r = room
        room.init("CYB-01")
        room.step(5)
        self.hot = room.step(95)
        room.forense = Mock(side_effect=self.execute)
        room.confirmar_presentacion = lambda: room.pantalla("estado")

    def execute(self, actor, command, **opts):
        if command == guest.PRESERVE:
            self.r.copia = dict(sha256=self.r.pantalla("estado")["sha256"], content="B", by=actor)
        elif command == guest.RESTORE:
            self.r.pantalla("restaurar", actor=actor)
        return dict(code=0, output="", pid=97)

    def run_cmd(self, command, role="analyst", confirm=True):
        return self.r.act("range", role, operation="terminal", command=command, confirm=confirm)

    def test_dependencia_al_mismo_instante(self):
        room = self.r
        before = self.hot["last"]
        value = room.ctrl.store.samples[-1]["values"]["TCS_BAT_A"]
        self.assertNotEqual(value, before["values"]["TCS_BAT_A"])
        room.config = "directa"
        self.assertEqual(room.ctrl.view(["analyst"])["last"]["values"]["TCS_BAT_A"], value)
        self.assertTrue(room.ctrl.store.state["course"]["flags"]["protected"])
        room.config = "retenida"
        self.assertEqual(room.ctrl.view(["analyst"])["last"], before)
        with patch.object(room, "fuente", side_effect=RuntimeError):
            last = room.ctrl.view(["analyst"])["last"]
            self.assertEqual(last["quality"]["TCS_BAT_A"], "INVALID")
            self.assertEqual(last["values"]["TCS_BAT_A"], value)
        self.assertNotIn("TCS_BAT_A", room.ctrl.store.state["last"]["quality"])

    def test_custodia_y_doble_contraste(self):
        with self.assertRaises(Forbidden):
            self.run_cmd(guest.PRESERVE, "observer")
        with self.assertRaises(Invalid):
            self.run_cmd(guest.PRESERVE, confirm=False)
        with self.assertRaises(Invalid):
            self.run_cmd(guest.RESTORE, "ground")
        self.r.forense.assert_not_called()
        self.run_cmd(guest.PRESERVE)
        with self.assertRaises(Invalid):
            self.run_cmd(guest.PRESERVE)
        with self.assertRaises(Invalid):
            self.run_cmd(guest.RESTORE, "ground")
        self.r.act(
            "record",
            "analyst",
            field="Escalamiento",
            owner="ground",
            text="Revisar la custodia y la sonda.",
        )
        with self.assertRaises(Forbidden):
            self.run_cmd(guest.RESTORE, "analyst")
        result = self.run_cmd(guest.RESTORE, "ground")
        info = result["course"]["range"]["forensics"]
        self.assertEqual(info["artifact"]["by"], "p-analyst")
        self.assertEqual(info["actions"][-1]["by"], "p-ground")
        self.assertEqual(len(info["events"]), 2)
        self.assertTrue(all("output" not in row for row in info["actions"]))
        self.assertTrue(result["alarms"]["TCS_HOT"]["active"])
        self.assertEqual(result["last"], self.r.ctrl.store.state["last"])
        for key, value in self.r.ctrl.store.samples[-1].items():
            self.assertEqual(result["last"][key], value)
        with patch.object(self.r, "fuente", side_effect=RuntimeError):
            self.r.step(5)
        self.assertTrue(self.r.ctrl.store.state["course"]["flags"]["protected"])
        self.r.step(5)
        self.assertFalse(self.r.ctrl.store.state["course"]["flags"]["protected"])
        with self.assertRaises(Invalid):
            self.r.inspect()

    def test_contingencia_no_confirmada(self):
        self.r.forense.side_effect = RuntimeError
        state = self.run_cmd(guest.PRESERVE)
        receipt = state["course"]["range"]["terminal"]["receipt"]
        self.assertFalse(receipt["ok"])
        self.assertLessEqual(receipt["started"], receipt["finished"])
        self.assertTrue(self.r.ctrl.store.state["course"]["flags"]["protected"])

    def test_huella_ajena_no_genera_evidencia(self):
        self.r.copia = dict(sha256="x", content="B", by="p-analyst")
        with self.assertRaises(Invalid):
            self.r.inspect("inspect")
        self.assertNotIn("repaired", self.r.ctrl.store.state["course"]["flags"])
