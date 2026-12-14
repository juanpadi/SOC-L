"""Contraste por órbita con Ñandú-1, SGP4, DE421 y planes públicos sin servicios."""

import unittest

from socl.avanzado import nave, plan
from socl.avanzado.archivo import Invalid
from socl.avanzado.control import initial


class Recursos(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.geo = plan.Geometry()
        cls.addClassCleanup(cls.geo.close)

    def setUp(self):
        self.s = initial("operativo", "Prueba sintética")
        self.ship = self.s["ship"]
        self.observe(0)

    def observe(self, t):
        self.s["t"] = t
        v = nave.telemetria(self.ship, self.geo.at(t, self.s))
        self.s["last"] = dict(values=v, t=t)
        if v["EPS_SUNLIT"]:
            self.s["lit_watts"] = v["EPS_SOLAR"]
        return v

    def forecast(self):
        windows, shadows = self.geo.calendar(self.s["t"])
        public = {k: v for k, v in self.s.items() if k not in ("ship", "tasks")}
        return plan.projection(public, shadows, self.s["commands"], windows, geo=self.geo)

    def test_48h_nominal_desde_contacto_y_durante_los(self):
        prediction = self.forecast()
        self.assertEqual(prediction["curve"][0], dict(t=0, soc=76, free=512, net=11.04))
        self.assertEqual(prediction["min_soc"], 71.65)
        self.assertEqual(prediction["curve"][-1]["soc"], 94.29)
        phases = {0: prediction}
        minimum = 100
        sun = link = generation = demand = 0
        for t in range(5, 2 * 86400 + 1, 5):
            env = self.geo.at(t, self.s)
            nave.paso(self.ship, 5, env)
            self.assertEqual(self.ship["mode"], "NOMINAL", t)
            self.assertLessEqual(self.ship["wh"], nave._capacity(self.ship))
            self.assertTrue(8 < self.ship["thermal"]["BAT"] < 23)
            self.assertTrue(4 < self.ship["thermal"]["CAM"] < 22)
            soc = nave._soc(self.ship)
            minimum = min(minimum, soc)
            panels, loads, _, _ = nave._power(self.ship, env)
            self.assertEqual(loads["AUX"], 12 if env["sunlit"] else 1)
            sun += int(env["sunlit"])
            link += int(env["link"])
            generation += sum(panels)
            demand += sum(loads.values())
            if t == 350:
                self.observe(t)
            if t in (3000, 6000):
                self.s["t"] = t
                stale = self.forecast()
                self.assertEqual(stale["age"], t - 350)
                self.assertAlmostEqual(stale["curve"][0]["soc"], soc, delta=0.01)
            if t % plan.HORIZON == 0:
                self.assertAlmostEqual(
                    phases[t - plan.HORIZON]["curve"][-1]["soc"], soc, delta=0.02
                )
                self.observe(t)
                phases[t] = self.forecast()
        steps = 2 * 86400 / 5
        self.assertAlmostEqual(sun / steps, 0.6363, places=4)
        self.assertAlmostEqual(link / steps, 0.04789, places=5)
        self.assertAlmostEqual(generation / steps, 28.32, places=2)
        self.assertAlmostEqual(demand / steps, 25.65, places=2)
        self.assertAlmostEqual(minimum, prediction["min_soc"], delta=0.01)
        self.assertAlmostEqual(soc, 95.6, places=2)
        self.assertEqual(self.ship["actions"], 0)

    def test_plan_y_carga_en_curso_sin_duplicar_recursos(self):
        acquire = dict(code="PAY_ACQUIRE", at=5, end=35, args=dict(id="CASO", priority=2))
        down = dict(code="PAY_DOWNLINK", at=45, end=70, args=dict(id="CASO"))
        plans = [
            dict(c, id=str(i), station="AUTO", status="EN COLA")
            for i, c in enumerate((acquire, down))
        ]
        expected = plan.check_plan(self.geo, self.s, plans)
        self.s["commands"] = plans
        self.assertEqual(expected["free"], 464)
        by_time = {p["t"]: p for p in expected["curve"]}
        self.assertEqual(by_time[5]["net"], -4.96)
        self.assertEqual(by_time[45]["net"], 5.04)
        self.assertEqual(by_time[69]["net"], 11.04)
        self.assertEqual(by_time[0]["free"], 512)
        self.assertEqual(by_time[5]["free"], 464)
        with self.assertRaisesRegex(Invalid, "descarga reservada"):
            plan.check_plan(self.geo, self.s, [dict(plans[1], id="2", at=85, end=110)])
        for t in range(5, plan.HORIZON + 1, 5):
            env = self.geo.at(t, self.s)
            nave.paso(self.ship, 5, env)
            if t <= 70:
                self.observe(t)
                for c in plans:
                    if c["at"] == t:
                        nave.ejecutar(self.ship, c["code"], c["args"], env)
                        c["status"] = "EJECUTADO"
                    if c["at"] < t:
                        c["status"] = "VERIFICADO"
                p = self.forecast()
                self.assertEqual(p["free"], 464)
                self.assertAlmostEqual(
                    p["curve"][-1]["soc"],
                    expected["curve"][-1]["soc"] - (18.46 / 0.94 * t / 3600 * 100 / 94.08),
                    delta=0.02,
                )
        self.assertAlmostEqual(nave._soc(self.ship), expected["curve"][-1]["soc"], delta=0.01)
        product = self.ship["products"][0]
        self.assertEqual((product["status"], product["sent"]), ("DELIVERED", 48))

    def test_reserva_y_espacio_son_restricciones_independientes(self):
        draft = dict(
            id="C",
            code="PAY_ACQUIRE",
            args=dict(id="ESC", priority=1),
            at=10,
            end=40,
            station="AUTO",
            status="APROBADO",
        )
        for fault, msg in (("BATTERY_LOW", "Reserva"), ("STORE_FULL", "Capacidad")):
            with self.subTest(fault=fault):
                self.ship = nave.inicial()
                nave.inyectar(self.ship, fault)
                self.observe(0)
                with self.assertRaisesRegex(Invalid, msg):
                    plan.check_plan(self.geo, self.s, [draft])
                with self.assertRaises(ValueError):
                    nave.ejecutar(self.ship, draft["code"], draft["args"], self.geo.at(0, self.s))
        self.assertEqual(self.s["last"]["values"]["OBC_FREE"], 32)

    def test_panel_y_restriccion_de_estacion(self):
        before = self.forecast()
        self.s["selection"] = "USH"
        limited = self.forecast()
        self.assertEqual(limited["curve"][0]["net"] - before["curve"][0]["net"], 4)
        self.s["selection"] = "AUTO"
        nave.inyectar(self.ship, "PANEL_DEGRADED")
        # Sin recepción, ninguna indicación de causa ni cambio de la proyección.
        self.assertEqual(before, self.forecast())
        self.observe(0)
        degraded = self.forecast()
        self.assertLess(degraded["min_soc"], 25)
        nave.ejecutar(
            self.ship, "EPS_CHANNEL", dict(channel="AUX", enabled=False), self.geo.at(0, self.s)
        )
        self.observe(0)
        reduced = self.forecast()
        self.assertGreater(reduced["min_soc"], degraded["min_soc"])
        self.assertEqual(reduced["curve"][0]["net"] - degraded["curve"][0]["net"], 12)

    def test_calefactor_observado_distinto_de_la_solicitud(self):
        env = self.geo.at(0, self.s)
        nave.inyectar(self.ship, "HEATER_STUCK")
        args = dict(heater="BAT", mode="OFF")
        nave.ejecutar(self.ship, "TCS_HEATER", args, env)
        tm = self.observe(0)
        self.assertTrue(tm["TCS_BAT_ON"])
        self.assertFalse(tm["TCS_BAT_CMD"])
        self.assertFalse(nave.verificar(tm, "TCS_HEATER", args))
