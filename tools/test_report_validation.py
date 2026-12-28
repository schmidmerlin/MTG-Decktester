import csv
import json
import tempfile
import unittest
from pathlib import Path

from report_validation import validate_report


class ReportValidationTests(unittest.TestCase):
    def make_report(self, folder):
        row = dict(bracket="B4", card="Example", origin="Testboard", category="Creature", rank_sum="3")
        for m in ("overall", "drawn", "played", "t4", "tutored"):
            row.update({m+"_n": 100, m+"_wins": 25, m+"_wr": 25, m+"_lo": 17, m+"_hi": 34})
        for m in ("drawn", "played", "t4"): row[m+"_rank"] = 1
        with (folder/"cards.csv").open("w", newline="") as f:
            w=csv.DictWriter(f, fieldnames=row);w.writeheader();w.writerow(row)
        (folder/"summary.json").write_text(json.dumps(dict(technical_limits=[], outcomes={})))
        (folder/"report.html").write_text("Drawn N Played N T4 N Rank sum")
        for name in ("sources.csv", "selection.json", "composition.csv"): (folder/name).touch()

    def test_accepts_complete_report(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d);self.make_report(p)
            self.assertEqual(validate_report(p, ["Example"], ["Example"], require_coverage=True)["status"], "passed")

    def test_rejects_missing_cards_and_columns(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d);self.make_report(p)
            with self.assertRaises(ValueError):validate_report(p, ["Example", "Missing"])
            (p/"report.html").write_text("Drawn N")
            with self.assertRaises(ValueError):validate_report(p, ["Example"])


if __name__ == "__main__":unittest.main()
