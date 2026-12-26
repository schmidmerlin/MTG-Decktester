import unittest
from bracket_contrast_views import bracket_rank_sums, direction, render

class ViewTests(unittest.TestCase):
    def test_ranks_and_missing(self):
        cards = []
        for name, wins, n in [('A', 15, 20), ('B', 15, 20), ('C', 10, 20), ('D', 5, 10)]:
            r = {'card': name}
            for b in ('b3', 'b4'):
                for m in ('drawn', 'played', 't4'):
                    r[f'{m}_{b}_n'] = n
                    r[f'{m}_{b}_wins'] = wins
            cards.append(r)
        sums = bracket_rank_sums(cards)
        self.assertEqual(sums['A']['b3'], 3)
        self.assertEqual(sums['B']['b4'], 3)
        self.assertEqual(sums['C']['b3'], 9)
        self.assertIsNone(sums['D']['b4'])
    def test_direction_and_missing(self):
        self.assertEqual(direction(dict(drawn_b3_standardized=1, drawn_b4_standardized=3), 'drawn'), ('b4', -2))
        self.assertEqual(direction({}, 'drawn'), ('missing', None))

if __name__ == '__main__':
    unittest.main()
