"""Controles de regresión y coherencia geométrica del escenario local."""

import json
import unittest
from unittest.mock import patch

from socl.flight import DAY, EPOCH, Flight


class FlightTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        offline = patch("skyfield.iokit.urlopen", side_effect=AssertionError("Acceso de red"))
        offline.start()
        cls.addClassCleanup(offline.stop)
        cls.flight = Flight()
        cls.addClassCleanup(cls.flight.close)

    def test_initial_contact(self):
        self.assertEqual(EPOCH.isoformat(), "2026-12-12T15:00:00+00:00")
        initial = self.flight.at(0)
        json.dumps(initial, allow_nan=False)
        self.assertTrue(initial["sunlit"])
        self.assertEqual(initial["link"], "COR")
        self.assertAlmostEqual(initial["lat"], -38.9013, places=3)
        self.assertAlmostEqual(initial["lon"], -64.1786, places=3)
        self.assertAlmostEqual(initial["alt_km"], 563.711, places=2)
        self.assertAlmostEqual(initial["speed_kms"], 7.5795, places=3)
        self.assertGreater(self.flight.passes(0)[0]["los"], 300)

    def test_contact_boundaries_and_peak(self):
        plan = self.flight.passes(0)
        json.dumps(plan, allow_nan=False)
        self.assertGreaterEqual(len(plan), 6)
        self.assertEqual(sorted(plan, key=lambda w: w["aos"]), plan)
        self.assertEqual({w["station"] for w in plan}, {"COR", "USH", "CAN"})
        for window in plan:
            aos, los, peak = (window[k] for k in ("aos", "los", "peak"))
            self.assertLessEqual(aos, peak)
            self.assertLess(peak, los)
            for t in (aos - 1, aos, peak, los - 1, los):
                with self.subTest(station=window["station"], t=t):
                    sites = {s["id"]: s for s in self.flight.at(t)["stations"]}
                    station = sites[window["station"]]
                    self.assertEqual(station["visible"], aos <= t < los)
                    self.assertEqual(station["visible"], station["el"] >= 10)
                    if t == peak:
                        self.assertAlmostEqual(station["el"], window["max_el"], places=6)
        self.assertIsNone(self.flight.at(plan[0]["los"])["link"])

    def test_pass_across_schedule_refresh(self):
        current = self.flight.passes(DAY - 1)[0]
        self.assertLess(current["aos"], DAY)
        self.assertEqual(current, self.flight.passes(DAY)[0])
        self.assertNotIn(current, self.flight.passes(current["los"]))

    def test_overlapping_sites_use_highest_elevation(self):
        for t, station in ((38621, "COR"), (38705, "USH")):
            state = self.flight.at(t)
            self.assertEqual(sum(s["visible"] for s in state["stations"]), 2)
            self.assertEqual(state["link"], station)

    def test_ground_track(self):
        path = self.flight.track(123)
        self.assertEqual(len(path), 201)
        for i in (0, 1, 99, 100, 101, 200):
            point = self.flight.at(123 + (i - 100) * 30)
            self.assertAlmostEqual(path[i][0], point["lon"], places=6)
            self.assertAlmostEqual(path[i][1], point["lat"], places=6)

    def test_batch_sunlight_matches_scalar(self):
        self.assertEqual(self.flight.sunlight([]), [])
        times = list(range(0, 5750, 2))
        flags = self.flight.sunlight(times)
        self.assertEqual(len(flags), len(times))
        self.assertEqual(set(flags), {True, False})
        for i in (0, 10, 1350, 2047, 2048, 2049, -1):
            self.assertIs(flags[i], self.flight.at(times[i])["sunlit"])
