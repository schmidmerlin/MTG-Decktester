import random
import unittest
from collections import Counter
from projects.sarkhan.run_exploratory import choose, baseline, oracle, is_land, composition, SWAPS
from projects.sarkhan.testboard_pilot import EXTRA

class ExplorationTest(unittest.TestCase):
    def test_distinct_and_deterministic(self):
        pool=list(EXTRA)
        eligible=[f"out{i}" for i in range(20)]
        counts={n:Counter() for n in pool}
        a=choose(random.Random(71),pool,counts,eligible)
        b=choose(random.Random(71),pool,counts,eligible)
        self.assertEqual(a,b)
        self.assertEqual(len(set(a[0])),SWAPS)
        self.assertEqual(len(set(a[1])),SWAPS)

    def test_selection_uses_coverage_only(self):
        pool=list(EXTRA)
        counts={n:Counter(drawn_n=100,t4_n=40) for n in pool}
        counts[pool[0]]=Counter(drawn_n=3,t4_n=1)
        chosen,_=choose(random.Random(2),pool,counts,[str(i) for i in range(9)])
        self.assertIn(pool[0],chosen)
        counts[pool[0]]["drawn_wins"]=999
        self.assertEqual((chosen,_),choose(random.Random(2),pool,counts,[str(i) for i in range(9)]))

    def test_baseline_composition(self):
        data=oracle()
        deck=baseline()
        from projects.sarkhan.audit import audit
        self.assertEqual(len(deck), audit()["cards"] - 1)
        self.assertGreater(composition(deck,data)["lands"],25)
        self.assertTrue(is_land("Island",data))
        self.assertTrue(all(not is_land(n,data) for n in EXTRA))

if __name__=="__main__":
    unittest.main()
