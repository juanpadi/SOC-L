"""Caso G del cuaderno docente. Ensayo local de los dos procesos, sin servidores web."""

import hashlib
import unittest
from pathlib import Path

from socl.avanzado.archivo import ROOT, Invalid
from socl.avanzado.control import Control
from tests.temporales import TemporaryDirectory


class Replanificacion(unittest.TestCase):
    def test_producto_conservado_entre_estaciones(self):
        tmp = ROOT / ".local/tmp"
        tmp.mkdir(parents=True, exist_ok=True)
        folder = Path(self.enterContext(TemporaryDirectory(dir=tmp)))
        control = Control(folder)
        self.addCleanup(control.close)

        def action(verb, role="controller", **args):
            control.execute(
                "prueba-" + role, [role], control.store.revision, dict(action=verb, **args)
            )
            return control.view(["controller"])

        def station(operation, name, reason):
            return action("station", "station", name=name, operation=operation, reason=reason)

        def downlink(site, at):
            return dict(code="PAY_DOWNLINK", args=dict(id="SUR1"), at=at, station=site)

        action("inject", "instructor", at=45, fault="GS_COR")
        plan = action(
            "plan",
            "planner",
            items=[
                dict(code="PAY_ACQUIRE", args=dict(id="SUR1", priority=2), at=5),
                downlink("COR", 90),
            ],
        )
        for item in plan["commands"]:
            action("release", id=item["id"])
        acquired = action("step", seconds=40)
        original = acquired["products"][0]
        self.assertEqual((original["t"], original["status"]), (35, "STORED"))
        self.assertEqual(acquired["last"]["station"], "COR")
        lost = action("step", seconds=5)
        self.assertIsNone(lost["now"]["station"])
        self.assertEqual(lost["last"], acquired["last"])
        self.assertEqual(lost["products"], [original])
        self.assertTrue(
            any(s["id"] == "COR" and s["visible"] and s["failed"] for s in lost["now"]["sites"])
        )
        with self.assertRaises(Invalid):
            control.download("SUR1")
        action("cancel", id=plan["commands"][1]["id"], reason="Córdoba fuera de servicio.")
        with self.assertRaises(Invalid):
            action("plan", "planner", items=[downlink("COR", 90)])
        station("select", "USH", "Próxima cobertura con margen suficiente.")
        change = action("plan", "planner", items=[downlink("USH", 5240)])
        action("release", id=change["commands"][-1]["id"])
        waiting = action("step", seconds=5225 - 45)
        self.assertEqual(waiting["last"], acquired["last"])
        first = action("step", seconds=5)
        self.assertEqual((first["last"]["station"], first["last"]["t"]), ("USH", 5230))
        self.assertGreater(first["last"]["values"]["EPS_SOC"], 25)
        self.assertEqual(first["products"], [original])
        end = action("step", seconds=40)
        self.assertEqual(
            [c["status"] for c in end["commands"]], ["VERIFICADO", "CANCELADO", "VERIFICADO"]
        )
        self.assertEqual(len(end["products"]), 1)
        self.assertEqual(end["products"][0], dict(original, status="DELIVERED", sent=48))
        self.assertEqual(hashlib.sha256(control.download("SUR1")).hexdigest(), original["digest"])
        self.assertEqual(end["last"]["values"]["OBC_FREE"], 464)
        self.assertEqual(end["last"]["values"]["PAY_DELIVERED"], 1)
        self.assertFalse(end["incidents"])
        with self.assertRaises(Invalid):
            station("recover", "COR", "Recuperación prematura.")
        station("maintenance", "COR", "Retirar de servicio para revisión.")
        station("recover", "COR", "Rehabilitación simulada.")
        station("enable", "COR", "Disponible para la siguiente ventana.")
        back = station("select", "AUTO", "Reanudar selección automática.")
        cor = next(s for s in back["now"]["sites"] if s["id"] == "COR")
        self.assertTrue(cor["available"])
        self.assertFalse(cor["visible"])
        handover = action("handover", text="Comprobar recepción por COR en el próximo pase.")
        self.assertFalse(handover["handover"]["restrictions"])
