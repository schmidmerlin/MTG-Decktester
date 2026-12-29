"""Check the saved retest without running games."""
import csv
import json
import unittest
from pathlib import Path

HERE = Path(__file__).parent


class RetestTests(unittest.TestCase):
    def test_saved_run(self):
        new = json.loads((HERE / 'n300-retest/results.json').read_text())
        old = json.loads((HERE / 'n300/results.json').read_text())
        for bracket in ('B3', 'B4'):
            result = new['brackets'][bracket]
            games = result['games']
            self.assertEqual(len(games), 300)
            self.assertEqual(len({g['seed'] for g in games}), 300)
            self.assertFalse({g['seed'] for g in games} &
                             {g['seed'] for g in old['brackets'][bracket]['games']})
            self.assertEqual(set(result['cards']), set(old['brackets'][bracket]['cards']))
            self.assertEqual(len(result['cards']), 96)
            valid = sum(g['outcome'] in ('win', 'loss', 'draw') for g in games)
            wins = sum(g['outcome'] == 'win' for g in games)
            for card in result['cards'].values():
                for n, w in [('drawn', 'drawn_wins'), ('played', 'played_wins'),
                             ('t4_access', 't4_wins')]:
                    self.assertLessEqual(card.get(w, 0), card.get(n, 0))
                    self.assertLessEqual(card.get(n, 0), valid)
                    self.assertLessEqual(card.get(w, 0), wins)
            with (HERE / f'results/n300-retest-{bracket.lower()}/cards.csv').open() as f:
                rows = list(csv.DictReader(f))
            self.assertEqual({r['card'] for r in rows}, set(result['cards']))
            self.assertEqual(len(rows), 96)
