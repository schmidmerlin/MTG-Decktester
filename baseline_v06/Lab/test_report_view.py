import unittest
from html.parser import HTMLParser
from run_report import html_report


class Headers(HTMLParser):
    def __init__(self):
        super().__init__()
        self.in_head = False
        self.buttons = 0
        self.headers = 0

    def handle_starttag(self, tag, attrs):
        if tag == "thead":
            self.in_head = True
        if self.in_head and tag == "th":
            self.headers += 1
        if self.in_head and tag == "button":
            self.buttons += 1

    def handle_endtag(self, tag):
        if tag == "thead":
            self.in_head = False


class ReportViewTests(unittest.TestCase):
    def test_swap_table_and_composition_headers_sort(self):
        data = dict(cohort="test", base_wr=50, outcomes={"win": 1, "loss": 1},
                    cards=[dict(card="<Card>", kind="unit", origin="new",
                                drawn_wr=50, drawn_n=2)],
                    composition={"land": {"35": dict(n=1, wr=100),
                                          "36": dict(n=1, wr=0)}})
        html = html_report(data)
        p = Headers()
        p.feed(html)
        self.assertEqual(p.headers, p.buttons)
        self.assertGreater(p.headers, 10)
        self.assertIn("&lt;Card&gt;", html)
        self.assertIn('data-sort=\'50\'', html)
        self.assertIn("data-missing", html)
        self.assertIn("table.sortable", html)


if __name__ == "__main__":
    unittest.main()
