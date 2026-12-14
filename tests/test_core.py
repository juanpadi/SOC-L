"""Pruebas de ÑANDÚ-1 en bases descartables de G, sin puertos ni reloj de pared."""

import math
import secrets
import shutil
import unittest
from pathlib import Path
from unittest.mock import patch

from socl.archive import Archive, IntegrityFault
from socl.frontend import BRAND
from socl.mission import CAPACITY_WH, MAX_T, Mission, Rejected, integrate, power
from socl.web import PASSWORD, TTL, make_app
from tests.temporales import TemporaryDirectory

BASE = "http://127.0.0.1:8765"


class LocalMission(unittest.TestCase):
    def setUp(self):
        root = Path(__file__).resolve().parents[1] / ".local" / "tmp"
        root.mkdir(parents=True, exist_ok=True)
        tmp = TemporaryDirectory(dir=root)
        self.addCleanup(tmp.cleanup)
        self.folder = Path(tmp.name)
        self.open_mission()
        self.addCleanup(self.shutdown)

    def open_mission(self):
        self.store = Archive(self.folder)
        self.mission = Mission(self.store)

    def shutdown(self):
        if self.mission:
            self.mission.close()
            self.mission = None


class ConsoleTests(LocalMission):
    @classmethod
    def setUpClass(cls):
        cls.password = secrets.token_hex(24)
        cls.digest = PASSWORD.hash(cls.password)

    def setUp(self):
        super().setUp()
        self.store.set_account("turno", "operador", self.digest)
        self.store.set_account("visita", "observador", self.digest)
        app = make_app(self.mission)
        app.testing = True
        self.client = app.test_client()

    def get(self, path, status=200):
        response = self.client.get(path, base_url=BASE)
        self.assertEqual(response.status_code, status, path)
        return response.get_json()

    def post(self, path, data, status=200, **headers):
        response = self.client.post(
            path, base_url=BASE, json=data, headers={"Origin": BASE, **headers}
        )
        self.assertEqual(response.status_code, status, response.get_data(as_text=True))
        return response

    def login(self, name="turno"):
        response = self.post("/api/login", dict(name=name, password=self.password))
        cookie = response.headers["Set-Cookie"]
        self.assertIn("HttpOnly", cookie)
        self.assertIn("SameSite=Strict", cookie)
        state = self.get("/api/state")
        self.assertEqual(state["user"]["name"], name)
        self.csrf = state["user"]["csrf"]
        self.rev = state["rev"]
        return state

    def action(self, code, status=200):
        payload = {"code": code, "rev": self.rev}
        reply = self.post("/api/action", payload, status, **{"X-CSRF": self.csrf}).get_json()
        if status == 200:
            self.assertEqual(reply["rev"], self.rev + 1)
            self.rev = reply["rev"]
        else:
            self.assertTrue(reply["error"])
            if status != 503:
                self.assertEqual(self.store.read()["rev"], self.rev)
        return reply

    def test_operator_heater_fault_through_verified_recovery(self):
        initial = self.login()
        self.assertEqual(initial["tm"]["mode"], "NOMINAL")
        self.assertIsNone(initial["alarm"])
        self.assertEqual(initial["tm"]["station"], "COR")
        self.assertEqual(self.get("/api/latest")["tm"], initial["tm"])
        self.assertGreater(len(initial["trend"]), 1)

        self.action("HEATER_FAULT")
        fault = self.get("/api/state")
        self.assertTrue(fault["tm"]["heater"])
        self.assertEqual(fault["tm"]["mode"], "SAFE")
        self.assertIn("THM-01", fault["alarm"]["cause"])
        self.assertIsNone(fault["alarm"]["ack"])
        self.action("ISOLATE", 409)
        self.action("ACK")
        self.action("ACK", 409)
        self.action("NOMINAL", 409)
        self.action("STEP60")
        self.action("STEP60")
        self.action("ISOLATE")
        hot = self.get("/api/state")
        self.assertFalse(hot["tm"]["heater"])
        self.assertEqual(hot["alarm"]["ack"], "turno")
        self.assertGreater(hot["tm"]["temp"], 38)
        self.assertEqual(hot["tm"]["mode"], "SAFE")
        self.action("NOMINAL", 409)
        self.action("STEP60")
        self.action("STEP60")
        self.assertLessEqual(self.get("/api/latest")["tm"]["temp"], 38)
        self.action("NOMINAL")
        self.action("VERIFY")

        final = self.get("/api/state")
        self.assertEqual(final["tm"]["mode"], "NOMINAL")
        self.assertIsNone(final["alarm"])
        history = self.get("/api/history")
        self.assertFalse(history["truncated"])
        rows = history["rows"]
        self.assertEqual([x["seq"] for x in rows], list(range(1, len(rows) + 1)))
        self.assertEqual(rows[-1], final["tm"])
        self.assertEqual(rows[fault["tm"]["seq"] - 1], fault["tm"])
        events = self.get("/api/events")["rows"][::-1]
        kinds = [e["kind"] for e in events]
        self.assertEqual(kinds.count("ALARMA"), 1)
        self.assertEqual(kinds.count("CIERRE"), 1)
        self.assertLess(kinds.index("ACK"), kinds.index("CIERRE"))
        self.assertEqual(kinds[-1], "INTEGRIDAD")
        accepted = [e for e in events if e["kind"] == "TC ACEPTADO"]
        verified = [e for e in events if e["kind"] == "TC VERIFICADO"]
        self.assertEqual([e["detail"].split(" · ")[1] for e in accepted], ["ISOLATE", "NOMINAL"])
        self.assertEqual(
            [e["detail"].split(" · ")[:2] for e in accepted],
            [e["detail"].split(" · ")[:2] for e in verified],
        )
        self.assertTrue(all(e["actor"] == "turno" for e in accepted + verified))

    def test_loss_of_signal_and_next_acquisition(self):
        start = self.login()
        first, second = start["passes"][:2]
        for _ in range(math.ceil((first["los"] - start["t"]) / 60)):
            self.action("STEP60")
        gap = self.get("/api/state")
        self.assertIsNone(gap["geo"]["link"])
        self.assertLess(gap["tm"]["t"], first["los"])
        self.assertLess(gap["tm"]["utc"], gap["now"])
        for code in ("SAFE", "ISOLATE", "NOMINAL", "HEATER_FAULT"):
            self.assertIn("Fuera de contacto", self.action(code, 409)["error"])
        self.action("STEP60")
        self.assertEqual(self.get("/api/latest")["tm"], gap["tm"])
        self.action("NEXT_PASS")
        resumed = self.get("/api/state")
        self.assertEqual(resumed["t"], second["aos"])
        self.assertEqual(resumed["tm"]["station"], second["station"])
        self.assertEqual(resumed["tm"]["seq"], gap["tm"]["seq"] + 1)
        self.assertEqual(resumed["tm"]["utc"], resumed["now"])
        self.assertEqual(resumed["rate"], 0)
        interval = f"start={gap['tm']['utc'] + 1}&end={resumed['now'] - 1}"
        self.assertEqual(self.get("/api/history?" + interval)["rows"], [])
        self.assertIn("LOS", [e["kind"] for e in resumed["events"]])
        self.action("SAFE")
        self.assertIn("OPS-01", self.get("/api/state")["alarm"]["cause"])

    def test_public_brand_assets_and_cache_revalidation(self):
        for name, mime in (
            ("austral.svg", "image/svg+xml"),
            ("austral-32.png", "image/png"),
            ("austral-180.png", "image/png"),
            ("socl.svg", "image/svg+xml"),
            ("socl-tinta.svg", "image/svg+xml"),
        ):
            url = "/socl/ui/brand/" + name
            with self.client.get(url, base_url=BASE) as response:
                self.assertEqual(response.mimetype, mime)
                self.assertEqual(response.data, (BRAND / name).read_bytes())
                self.assertTrue(response.cache_control.no_cache)
                headers = {"If-None-Match": response.headers["ETag"]}
            with self.client.get(url, base_url=BASE, headers=headers) as cached:
                self.assertEqual(cached.status_code, 304)
        with self.client.get("/favicon.ico", base_url=BASE) as fallback:
            self.assertIn(fallback.mimetype, ("image/x-icon", "image/vnd.microsoft.icon"))
            self.assertEqual(fallback.data, (BRAND / "austral.ico").read_bytes())
        self.get("/socl/ui/brand/index.html", 404)
        self.get("/socl/ui/index.html", 404)

    def test_private_routes_session_expiry_and_logout(self):
        for path in ("/api/state", "/api/latest", "/api/events", "/api/history", "/mct"):
            self.get(path, 401)
        with self.client.get("/", base_url=BASE) as page:
            self.assertEqual(page.status_code, 200)
            self.assertNotIn("unsafe-eval", page.headers["Content-Security-Policy"])
            self.assertIn("connect-src 'self'", page.headers["Content-Security-Policy"])
        self.get("/static/mct.html", 404)
        self.get("/asset/unknown", 404)
        with patch("socl.web.monotonic", return_value=100) as clock:
            self.login()
            with self.client.get("/mct", base_url=BASE) as page:
                self.assertEqual(page.status_code, 200)
                self.assertIn(b"/openmct/openmct.js", page.data)
            state = self.client.get("/api/state", base_url=BASE)
            self.assertEqual(state.headers["Cache-Control"], "no-store")
            self.assertIn("frame-ancestors 'none'", state.headers["Content-Security-Policy"])
            self.assertNotIn("unsafe-eval", state.headers["Content-Security-Policy"])
            clock.return_value += TTL
            self.get("/api/latest", 401)
        self.login()
        self.post("/api/logout", {}, **{"X-CSRF": self.csrf})
        self.get("/api/state", 401)
        self.assertEqual(self.store.rows("events", 1)[0]["kind"], "SALIDA")

    def test_origin_content_and_csrf_guards(self):
        self.login()
        payload = dict(code="SAFE", rev=self.rev)
        self.post("/api/action", payload, 403, Origin="http://127.0.0.1:9876")
        self.post("/api/action", payload, 403)
        self.post("/api/action", [], 400)
        self.post("/api/action", {"code": "x" * 4097}, 413)
        self.assertEqual(
            self.client.post(
                "/api/action", data="{}", base_url=BASE, headers={"Origin": BASE}
            ).status_code,
            403,
        )
        self.assertEqual(
            self.client.get("/api/state", base_url="http://127.0.0.1:9876").status_code, 403
        )
        self.assertEqual(
            self.client.get(
                "/api/state", base_url=BASE, environ_overrides={"REMOTE_ADDR": "192.0.2.1"}
            ).status_code,
            403,
        )
        self.assertEqual(self.store.read()["rev"], self.rev)
        self.assertFalse(self.store.read()["safe"])
        self.assertEqual(self.store.rows("events", 1)[0]["kind"], "RECHAZO")

    def test_observer_cannot_control_mission(self):
        state = self.login("visita")
        self.assertEqual(state["user"]["role"], "observador")
        self.assertTrue(self.get("/api/history")["rows"])
        for code in ("HEATER_FAULT", "SAFE", "NEXT_PASS", "ACK", "VERIFY", "RUN"):
            self.action(code, 403)
        self.assertEqual(state["tm"], self.get("/api/latest")["tm"])
        rejected = self.get("/api/events")["rows"][0]
        self.assertEqual((rejected["kind"], rejected["actor"]), ("RECHAZO", "visita"))

    def test_login_failure_window_and_redaction(self):
        with patch("socl.web.monotonic", return_value=100) as clock:
            for _ in range(5):
                self.post("/api/login", {"name": "desconocido", "password": self.password}, 401)
            self.post("/api/login", {"name": "turno", "password": self.password}, 429)
            clock.return_value += 60
            self.login()
            # Consultar con el mismo reloj que emitió la sesión de prueba.
            events = self.get("/api/events")["rows"]
        self.assertEqual(sum(e["kind"] == "ACCESO FALLIDO" for e in events), 5)
        for private in (self.password, self.digest, self.csrf):
            self.assertNotIn(private, str(events))

    def test_history_bounds_stale_revision_and_action_catalog(self):
        state = self.login()
        for query in ("start=-1", "start=7&end=6", "end=abc", f"end={2**63}"):
            self.get("/api/history?" + query, 400)
        utc = state["now"]
        self.assertEqual(self.get(f"/api/history?start={utc}&end={utc}")["rows"], [state["tm"]])
        self.action("NOT_IN_CATALOG", 409)
        self.action(["SAFE"], 409)
        self.action("RUN")
        for stale in (state["rev"], True, None):
            self.post("/api/action", dict(code="SAFE", rev=stale), 409, **{"X-CSRF": self.csrf})
        self.assertFalse(self.store.read()["safe"])
        self.assertEqual(self.store.read()["rate"], 1)
        self.action("PAUSE")

    def test_integrity_fault_latches_and_blocks_commands(self):
        self.login()
        before = self.store.db.execute("SELECT body,tag FROM checkpoint").fetchone()
        with self.store.db:
            self.store.db.execute("UPDATE tm SET tag='corrupto' WHERE seq=1")
        self.action("VERIFY", 503)
        self.assertTrue(self.mission.fault)
        self.action("SAFE", 503)
        for path in ("/api/state", "/api/latest", "/api/history", "/api/events", "/mct"):
            self.assertIn("integridad", self.get(path, 503)["error"])
        self.post("/api/login", dict(name="turno", password=self.password), 503)
        self.assertEqual(
            self.store.db.execute("SELECT body,tag FROM checkpoint").fetchone(), before
        )

    def test_deleted_account_invalidates_existing_session(self):
        self.login()
        with self.store.db:
            self.store.db.execute("DELETE FROM accounts WHERE name='visita'")
        self.get("/api/state", 503)
        self.action("RUN", 503)
        self.assertTrue(self.store.compromised)

    def test_fault_detected_outside_http_is_reported_to_clients(self):
        self.login()
        with self.store.db:
            self.store.db.execute("DELETE FROM checkpoint")
        with self.assertRaises(IntegrityFault):
            self.store.read()
        self.get("/api/latest", 503)
        self.assertIn("integridad", self.mission.fault)


class ArchiveTests(LocalMission):
    def test_signed_account_cannot_revert_after_role_change(self):
        self.store.set_account("turno", "operador", "primera")
        old = self.store.db.execute("SELECT name,role,digest,tag FROM accounts").fetchone()
        self.store.set_account("turno", "observador", "segunda")
        self.assertEqual(self.store.account("turno"), ("observador", "segunda"))
        self.store.verify()
        updated = self.store.db.execute("SELECT name,role,digest,tag FROM accounts").fetchone()
        with self.store.db:
            self.store.db.execute("INSERT OR REPLACE INTO accounts VALUES(?,?,?,?)", old)
        with self.assertRaisesRegex(IntegrityFault, "Padrón"):
            self.store.account("turno")
        # Corregir la fila en caliente no desbloquea el archivo.
        with self.store.db:
            self.store.db.execute("INSERT OR REPLACE INTO accounts VALUES(?,?,?,?)", updated)
        with self.assertRaises(IntegrityFault):
            self.store.verify()
        self.shutdown()
        self.open_mission()
        self.assertEqual(self.store.account("turno"), ("observador", "segunda"))

    def test_clock_updates_checkpoint_on_each_tick(self):
        before = self.store.read()
        self.mission.action("turno", "operador", "X10", before["rev"])
        with patch.object(self.mission.stopped, "wait", side_effect=[False, False, True]):
            self.mission.start()
            self.mission.thread.join(timeout=5)
            self.assertFalse(self.mission.thread.is_alive())
        after = self.store.read()
        self.assertIsNone(self.mission.fault)
        self.assertEqual(after["t"], before["t"] + 20)
        self.assertEqual(after["tm"]["t"], after["t"])
        self.store.verify()

    def test_battery_protection_hysteresis(self):
        with self.store.transaction() as state:
            state["wh"] = CAPACITY_WH * 0.24
            self.mission.advance(state, state["t"] + 2)
        low = self.store.read()
        self.assertIn("EPS-01", low["alarm"]["cause"])
        self.assertTrue(low["safe"])
        rev = self.mission.action("turno", "operador", "ACK", low["rev"])
        with self.assertRaises(Rejected):
            self.mission.action("turno", "operador", "NOMINAL", rev)
        # Umbral de retorno inclusivo. La temperatura también está en el límite.
        with self.store.transaction() as state:
            state.update(wh=0.35 * CAPACITY_WH, temp=38)
            self.mission.receive(state, self.mission.flight.at(state["t"]))
        self.mission.action("turno", "operador", "NOMINAL", rev)
        self.assertEqual(self.store.read()["tm"]["mode"], "NOMINAL")
        self.assertIsNone(self.store.read()["alarm"])

    def test_reject_truncated_or_mismatched_integrity_key(self):
        self.shutdown()
        key = self.folder / "integrity.key"
        for content in (b"", secrets.token_bytes(32)):
            key.write_bytes(content)
            with self.assertRaises(IntegrityFault):
                Archive(self.folder)

    def test_resume_paused_with_alarm_and_history(self):
        rev = self.store.read()["rev"]
        for code in ("HEATER_FAULT", "ACK", "X60"):
            rev = self.mission.action("turno", "operador", code, rev)
        original = self.store.read()
        self.assertEqual(original["rate"], 60)
        self.shutdown()
        self.open_mission()
        restored = self.store.read()
        for key in ("t", "heater", "safe", "alarm", "tm", "wh", "temp"):
            self.assertEqual(restored[key], original[key])
        self.assertEqual(restored["rate"], 0)
        self.assertEqual(restored["rev"], rev + 1)
        self.assertEqual(self.store.rows("events", 1)[0]["kind"], "REINICIO")
        self.mission.action("turno", "operador", "ISOLATE", restored["rev"])
        self.assertFalse(self.store.read()["tm"]["heater"])
        self.store.verify()

    def test_failed_transaction_leaves_no_partial_event(self):
        before = self.store.read()
        events = self.store.rows("events", 100)
        with self.assertRaisesRegex(RuntimeError, "interrupción"):
            with self.store.transaction() as s:
                self.store.event(s, "PRUEBA", "Evento transitorio")
                s["t"] += 1
                raise RuntimeError("interrupción")
        self.assertEqual(before, self.store.read())
        self.assertEqual(events, self.store.rows("events", 100))
        self.store.verify()

    def test_detect_changes_and_restore_consistent_copy(self):
        self.store.set_account("visita", "observador", "digest-de-prueba")
        expected = self.store.read()
        self.shutdown()
        current = self.folder / "mission.sqlite"
        backup = self.folder / "copy.sqlite"
        shutil.copyfile(current, backup)
        for statement in (
            "UPDATE tm SET body='{}' WHERE seq=1",
            "UPDATE tm SET utc=0 WHERE seq=1",
            "DELETE FROM events WHERE seq=(SELECT MAX(seq) FROM events)",
            "UPDATE checkpoint SET body='{}'",
            "DELETE FROM checkpoint",
            "UPDATE accounts SET role='operador'",
            "DELETE FROM accounts",
            "UPDATE accounts SET tag=NULL",
            "DROP TABLE accounts",
        ):
            with self.subTest(statement=statement):
                store = Archive(self.folder)
                try:
                    with store.db:
                        store.db.execute(statement)
                finally:
                    store.close()
                with self.assertRaises(IntegrityFault):
                    Archive(self.folder)
                shutil.copyfile(backup, current)
        current.write_bytes(b"archivo ilegible")
        with self.assertRaises(IntegrityFault):
            Archive(self.folder)
        shutil.copyfile(backup, current)
        self.open_mission()
        self.assertEqual(self.store.read()["tm"], expected["tm"])
        self.assertEqual(self.store.account("visita")[0], "observador")
        self.store.verify()

    def test_clock_stops_at_scenario_limit(self):
        with self.store.transaction() as state:
            state["t"] = MAX_T - 1
            state["rate"] = 60
            self.mission.advance(state, MAX_T + 59)
        self.assertEqual(self.store.read()["t"], MAX_T)
        self.assertEqual(self.store.read()["rate"], 0)
        for code in ("RUN", "NEXT_PASS", "STEP60"):
            with self.assertRaises(Rejected):
                self.mission.action("turno", "operador", code, self.store.read()["rev"])


class EnergyTests(unittest.TestCase):
    def test_thermal_solution_and_capacity_bounds(self):
        s = dict(wh=73.0, safe=False, heater=False, temp=23.0)
        self.assertEqual(power(s, True, True), (46, 24))
        integrate(s, 60, True, True)
        self.assertAlmostEqual(s["wh"], 73 + 22 * 0.92 / 60)
        self.assertAlmostEqual(s["temp"], 34.32 + (23 - 34.32) * math.exp(-0.5))
        s["wh"] = CAPACITY_WH
        integrate(s, 60, True, True)
        self.assertEqual(s["wh"], CAPACITY_WH)
        s["wh"] = CAPACITY_WH * 0.25
        integrate(s, 60, False, False)
        self.assertAlmostEqual(s["wh"], CAPACITY_WH * 0.25 - 19 / 0.94 / 60)
        self.assertTrue(s["safe"])
        self.assertEqual(power(s, False, False), (0, 11))
        integrate(s, 86400, False, False)
        self.assertEqual(s["wh"], 0)
