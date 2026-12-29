import csv
import unittest
from collections import Counter
from pathlib import Path

HERE = Path(__file__).parent


class PlausibilityReviewTests(unittest.TestCase):
    def test_all_cards_and_rationales(self):
        notes = [line.split('|', 2) for line in (HERE / 'plausibility_notes.txt').read_text().splitlines()]
        self.assertEqual([int(n[0]) for n in notes], list(range(96)))
        self.assertTrue(all(n[1] in 'HMLI' and n[2] for n in notes))
        audit = [line.split('|', 2) for line in
                 (HERE / 'plausibility_code_audit.txt').read_text().splitlines()]
        self.assertEqual([int(n[0]) for n in audit], list(range(96)))
        self.assertTrue(all(n[1] in ('D', 'P', 'V', 'U') and n[2] for n in audit))

    def test_metrics_preserved(self):
        with (HERE / 'results/n300-plausibility/combined.csv').open() as f:
            combined = list(csv.DictReader(f))
        for bracket in ('b3', 'b4'):
            with (HERE / f'results/n300-{bracket}/cards.csv').open() as f:
                source = list(csv.DictReader(f))
            self.assertEqual([r['card'] for r in combined], [r['card'] for r in source])
            for a, b in zip(combined, source):
                for metric in ('overall', 'drawn', 'played', 't4'):
                    for field in ('n', 'wins', 'wr', 'lo', 'hi'):
                        self.assertEqual(a[f'{bracket}_{metric}_{field}'], b[f'{metric}_{field}'])
