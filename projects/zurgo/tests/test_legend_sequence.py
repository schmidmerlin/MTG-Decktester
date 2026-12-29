import sys
import unittest
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from legend_sequence import resolve_zurgo_batch

class LegendTests(unittest.TestCase):
    def test_siegebreaker_three_opponents(self):
        x = resolve_zurgo_batch(3)
        self.assertEqual((x.created, x.departed, x.cards, x.survivors), (3,2,6,1))
    def test_four_simultaneous_copies(self):
        self.assertEqual(resolve_zurgo_batch(4).cards, 12)
    def test_original_still_present(self):
        x = resolve_zurgo_batch(3, original_present=True)
        self.assertEqual((x.departed, x.cards), (3,12))
    def test_separate_isshin_resolutions(self):
        first = resolve_zurgo_batch(3)
        second = resolve_zurgo_batch(3, existing=first.survivors)
        self.assertEqual(first.cards + second.cards, 18)
    def test_token_replacement(self):
        x = resolve_zurgo_batch(3, token_doublers=1)
        self.assertEqual((x.created, x.cards), (6,30))
    def test_nonattacking_departures(self):
        x = resolve_zurgo_batch(3, attacking=False)
        self.assertEqual((x.cards, x.opponent_life_loss), (0,6))
    def test_no_opponents(self):
        self.assertEqual(resolve_zurgo_batch(0).cards, 0)

if __name__ == '__main__': unittest.main()
