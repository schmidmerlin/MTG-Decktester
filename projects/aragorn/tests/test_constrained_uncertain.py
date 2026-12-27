import random,unittest
from run_constrained_uncertain import pick

class ConstrainedSelectionTests(unittest.TestCase):
    def test_prefer_undercovered(self):
        self.assertEqual(set(pick(['a','b','c','d'],{'a','b'},2,random.Random(1))),{'a','b'})
    def test_fill_without_duplicates(self):
        result=pick(['a','b','c','d'],{'a'},3,random.Random(1))
        self.assertIn('a',result);self.assertEqual(len(set(result)),3)
    def test_zero_slots(self):
        self.assertEqual(pick(['a'],{'a'},0,random.Random(1)),[])
if __name__=='__main__':unittest.main()
