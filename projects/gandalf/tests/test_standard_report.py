import csv
import json
import re
import tempfile
import unittest
from pathlib import Path

from projects.gandalf.render_standard_report import ROOT, build


class StandardReportTests(unittest.TestCase):
    def test_saved_cohort_renders_without_changing_metrics(self):
        source = ROOT / "projects/gandalf/results/pool_b3_exploration"
        with tempfile.TemporaryDirectory() as directory:
            dest = Path(directory)
            build(source, dest)
            with (source / "cards.csv").open(newline="") as f:
                original = {r["card"]: r for r in csv.DictReader(f)}
            with (dest / "cards.csv").open(newline="") as f:
                published = {r["card"]: r for r in csv.DictReader(f)}
            self.assertEqual(original.keys(), published.keys())
            for name, row in published.items():
                for metric in ("drawn", "played", "t4", "overall"):
                    for field in ("n", "wins", "wr", "lo", "hi"):
                        self.assertEqual(row[metric + "_" + field],
                                         original[name][metric + "_" + field])
            page = (dest / "report.html").read_text()
            payload = re.search(r'<script id="inspect-json" type="application/json">(.*?)</script>', page, re.S)[1]
            inspector = json.loads(payload)
            self.assertEqual(inspector.keys(), original.keys())
            self.assertEqual(page.count('class="inspect-link" data-card='), len(original))
            self.assertIn('id="q"', page)
            self.assertTrue(all("Tutored" not in r["brackets"]["B3"]["metrics"]
                                for r in inspector.values()))
