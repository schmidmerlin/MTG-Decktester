import csv
import json
import re
import tempfile
import unittest
from html.parser import HTMLParser
from pathlib import Path

from render_report_shell import TEMPLATE, render_run


class TableCheck(HTMLParser):
    def __init__(self):
        super().__init__()
        self.in_cards = False
        self.headers = 0
        self.rows = 0

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        if tag == "table" and attrs.get("id") == "cards":
            self.in_cards = True
        if self.in_cards and tag == "th":
            self.headers += 1
        if self.in_cards and tag == "button" and "data-card" in attrs:
            self.rows += 1

    def handle_endtag(self, tag):
        if tag == "table":
            self.in_cards = False


class ShellTests(unittest.TestCase):
    def test_empty_template(self):
        page = TEMPLATE.read_text()
        self.assertIn('id="inspect-json" type="application/json">{}</script>', page)
        self.assertNotIn("Aragorn", page)
        self.assertIn("card-inspector", page)

    def test_render_round_trip(self):
        with tempfile.TemporaryDirectory() as tmp:
            run = Path(tmp)
            row = dict(bracket="B4", card='Test <card> & "name"', origin="Main",
                       category="Creature", drawn_n="100", drawn_wr="25",
                       drawn_lo="18", drawn_hi="34", played_n="0", t4_n="40",
                       t4_wr="20", reason="A < B", assessment="Uncertain")
            with (run / "cards.csv").open("w", newline="") as f:
                writer = csv.DictWriter(f, fieldnames=row)
                writer.writeheader()
                writer.writerow(row)
            (run / "summary.json").write_text(json.dumps({"outcomes": {"B4 swaps": {"win": 1}}}))
            page = render_run(run, "B4", title="Test <title>")
            check = TableCheck()
            check.feed(page)
            self.assertEqual(check.headers, 23)
            self.assertEqual(check.rows, 1)
            self.assertIn("Test &lt;title&gt;", page)
            payload = re.search(r'<script id="inspect-json" type="application/json">(.*?)</script>', page, re.S)[1]
            self.assertIn(row["card"], json.loads(payload))
            self.assertNotIn('href="sources.csv"', page)
            self.assertIn("95% Wilson interval", page)


if __name__ == "__main__":
    unittest.main()
