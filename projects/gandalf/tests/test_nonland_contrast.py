import unittest
from fractions import Fraction
from projects.gandalf.report_nonland_contrast import rank

class NonlandContrastTests(unittest.TestCase):
    def test_competition_ranks_and_exact_ties(self):
        self.assertEqual(rank({'a':Fraction(2,3),'b':Fraction(4,6),'c':Fraction(1,2)}),
                         {'a':1,'b':1,'c':3})
