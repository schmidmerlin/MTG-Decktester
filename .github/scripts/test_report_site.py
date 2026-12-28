import json
import sys
import tempfile
import unittest
from pathlib import Path

from report_site import build, missing_links, stage


class ReportSiteTests(unittest.TestCase):
    def test_stage_and_build(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            src = root / "source"
            src.mkdir()
            sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "tools"))
            from test_report_validation import ReportValidationTests
            ReportValidationTests().make_report(src)
            dest = root / "reports" / "deck" / "run"
            stage(src, dest, ["report.html", "cards.csv", "summary.json", "sources.csv",
                              "selection.json", "composition.csv"])
            self.assertEqual(missing_links(dest / "report.html", dest), [])
            site = root / "site"
            build(root / "reports", site)
            self.assertEqual(json.loads((site / "report-index.json").read_text()),
                             ["reports/deck/run/report.html"])
            self.assertEqual(len((site / "report-site.sha256").read_text().strip()), 64)

    def test_missing_or_unlisted_files_rejected(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "report.html").write_text('<a href="missing.csv">Missing</a>')
            with self.assertRaises(ValueError):
                stage(root, root / "dest", ["report.html"])
            self.assertFalse((root / "dest").exists())
            with self.assertRaises(ValueError):
                stage(root, root / "dest", ["report.html", "../private.json"])


if __name__ == "__main__":
    unittest.main()
