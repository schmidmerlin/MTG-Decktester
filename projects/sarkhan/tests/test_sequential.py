import unittest
from projects.sarkhan.run_sequential import paired, ALPHA


class SequentialTest(unittest.TestCase):
    def test_paired_excludes_limits(self):
        x = paired([0, 1, None, 0], [1, 0, 1, None])
        self.assertEqual((x['pairs'], x['gains'], x['losses']), (2, 1, 1))
        self.assertFalse(x['confirmed'])

    def test_confirm_only_positive_significant(self):
        self.assertTrue(paired([0]*20, [1]*20)['confirmed'])
        self.assertFalse(paired([1]*20, [0]*20)['confirmed'])
        self.assertFalse(paired([0]*4, [1]*4)['confirmed'])
        self.assertLess(ALPHA, .05)
