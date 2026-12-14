"""Coherencia del SGSI experimental. Sólo se leen documentos del repositorio."""

import re
import unittest
from collections import Counter
from pathlib import Path
from urllib.parse import urlsplit

ROOT = Path(__file__).resolve().parents[1]
SGSI = ROOT / "docs/etapa5/sgsi"
ROLES = {"DIR", "OPS", "IAM", "PLA", "SOC", "DEV", "REV"}


def ids(prefix, size):
    return {f"{prefix}{number:02}" for number in range(1, size + 1)}


def rows(document, pattern):
    for line in (SGSI / document).read_text(encoding="utf-8").splitlines():
        if line.startswith("|") and line.endswith("|"):
            cells = [cell.strip() for cell in line[1:-1].split("|")]
            if re.fullmatch(pattern, cells[0]):
                yield cells


class SgsiTests(unittest.TestCase):
    def index(self, doc, pattern, expected):
        entries = list(rows(doc, pattern))
        self.assertCountEqual([entry[0] for entry in entries], expected, doc)
        return {entry[0]: entry[1:] for entry in entries}

    def refs(self, field, valid):
        self.assertTrue(field)
        refs = field.split()
        self.assertEqual(len(refs), len(set(refs)), field)
        self.assertFalse(set(refs).difference(valid), field)
        return refs

    def setUp(self):
        self.assets = self.index("README.md", r"AC\d+", ids("AC", 14))
        self.risks = self.index("riesgos.md", r"R\d+", ids("R", 17))
        self.plans = self.index("riesgos.md", r"T\d+", ids("T", 17))
        self.evidence = self.index("evidencias.md", r"E\d+", ids("E", 20) | {"E00"})
        annex = {
            f"A.{group}.{i}"
            for group, count in enumerate((37, 8, 14, 34), 5)
            for i in range(1, count + 1)
        }
        self.controls = self.index("aplicabilidad.md", r"A\..+", annex)

    def test_references_stay_in_repository(self):
        for doc in SGSI.glob("*.md"):
            links = re.findall(r"\]\(([^)]+)\)", doc.read_text(encoding="utf-8"))
            self.assertTrue(links, doc)
            for url in links:
                with self.subTest(doc=doc.name, link=url):
                    parts = urlsplit(url)
                    if parts.scheme == "https":
                        self.assertIn(
                            parts.hostname,
                            {
                                "www.iso.org",
                                "committee.iso.org",
                                "webstore.iec.ch",
                                "nvlpubs.nist.gov",
                                "csrc.nist.gov",
                            },
                        )
                        continue
                    self.assertFalse(parts.scheme or parts.netloc)
                    target = (doc.parent / parts.path).resolve()
                    self.assertTrue(target.is_relative_to(ROOT))
                    self.assertNotIn(".local", target.relative_to(ROOT).parts)
                    self.assertTrue(target.is_file(), target)
        for kind, artifacts, limitation in self.evidence.values():
            self.assertTrue(kind and limitation)
            self.assertIn("](", artifacts)

    def test_inventory_and_gaps(self):
        self.index("README.md", r"[A-Z]{3}", ROLES | {"PUB", "INT", "RES", "SEC"})
        for asset, (_, category, impact, owner, sources) in self.assets.items():
            with self.subTest(asset=asset):
                self.assertIn(category, {"PUB", "INT", "RES", "SEC"})
                self.assertRegex(impact, r"^[1-5]/[1-5]/[1-5]$")
                self.assertIn(owner, ROLES)
                self.refs(sources, self.evidence)
        gaps = self.index("README.md", r"B\d+", ids("B", 8))
        for _, description, owner, plans in gaps.values():
            self.assertTrue(description)
            self.assertIn(owner, ROLES)
            self.refs(plans, self.plans)

    def test_risk_scores_priorities_and_grid(self):
        def score(field):
            self.assertRegex(field, r"^[1-5]×[1-5]=\d+$")
            p, i, total = map(int, re.split("[×=]", field))
            self.assertEqual(p * i, total)
            return p, i, total

        grid = [row for row in rows("riesgos.md", r"[1-5]") if len(row) == 6]
        self.assertCountEqual([p for p, *_ in grid], list("12345"))
        cells = {}
        for probability, *row in grid:
            for impact, field in enumerate(row, 1):
                if field == "—":
                    continue
                for key in self.refs(field, self.risks):
                    self.assertNotIn(key, cells)
                    cells[key] = (int(probability), impact)
        self.assertEqual(cells.keys(), self.risks.keys())
        levels = Counter()
        assets = set()
        for key, (
            items,
            _,
            owner,
            initial,
            residual,
            level,
            goal,
            why,
            sources,
            plan,
        ) in self.risks.items():
            with self.subTest(risk=key):
                assets.update(self.refs(items, self.assets))
                self.assertIn(owner, ROLES)
                self.assertTrue(why)
                self.refs(sources, self.evidence)
                p, i, value = score(residual)
                self.assertEqual(cells[key], (p, i))
                self.assertLessEqual(value, score(initial)[2])
                self.assertLessEqual(score(goal)[2], value)
                priority, deadline = next(
                    (label, due)
                    for low, label, due in (
                        (15, "Crítico", "D+7"),
                        (10, "Alto", "D+30"),
                        (5, "Moderado", "D+60"),
                        (1, "Bajo", None),
                    )
                    if value >= low
                )
                self.assertEqual(level, priority)
                levels[level] += 1
                self.assertEqual(self.plans[plan][0], key)
                self.assertEqual(self.plans[plan][2], deadline)
        self.assertEqual(assets, self.assets.keys())
        self.assertEqual(levels, {"Crítico": 7, "Alto": 8, "Moderado": 2})

    def test_controls_and_treatment_traceability(self):
        counts = Counter()
        for key, (applies, state, owner, risks, sources, reason) in self.controls.items():
            with self.subTest(control=key):
                self.assertEqual(applies, "No" if state == "NA" else "Sí")
                self.assertIn(owner, ROLES)
                self.refs(risks, self.risks)
                refs = self.refs(sources, self.evidence)
                if state in {"V", "P"}:
                    self.assertTrue(set(refs) - {"E00", "E18"})
                self.assertTrue(reason)
                counts[state] += 1
        self.assertEqual(counts, {"V": 2, "P": 48, "ND": 35, "NA": 8})
        for key, (risk, owner, _, work, test, controls) in self.plans.items():
            with self.subTest(plan=key):
                self.assertIn(owner, ROLES)
                self.assertTrue(work and test)
                self.assertEqual(self.risks[risk][-1], key)
                for control in self.refs(controls, self.controls):
                    self.assertEqual(self.controls[control][0], "Sí")
                    self.assertIn(risk, self.controls[control][3].split(), control)
        mission = self.index("aplicabilidad.md", r"M\d+", ids("M", 3))
        for owner, risks, criteria, sources in mission.values():
            self.assertIn(owner, ROLES)
            self.assertTrue(criteria)
            self.refs(risks, self.risks)
            self.refs(sources, self.evidence)
        later = list(rows("evidencias.md", r"N\d+ · .+"))
        self.assertCountEqual([row[0].split()[0] for row in later], ids("N", 6))
        for source, result, related, limit in later:
            self.assertTrue(result and limit)
            self.assertIn("](", source)
            risks, plans, controls = related.split(" · ")
            targeted = [self.plans[key][0] for key in self.refs(plans, self.plans)]
            self.assertCountEqual(self.refs(risks, self.risks), targeted)
            self.refs(controls, self.controls)
