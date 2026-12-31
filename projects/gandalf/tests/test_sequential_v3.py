import unittest
from projects.gandalf.run_sequential_v3 import PAIRS, paired
from projects.gandalf.run_confirmed_v2 import base
from projects.gandalf.pool_review import legal_deck

class SequentialV3Tests(unittest.TestCase):
    def test_all_requested_pairs_are_legal(self):
        main=base()
        for incoming,outgoing in PAIRS:
            self.assertIn(outgoing,main)
            self.assertNotIn(incoming,main)
            self.assertTrue(legal_deck([incoming if n==outgoing else n for n in main]))

    def test_paired_limits_excluded_and_discordance(self):
        def r(i,o):return dict(seed=i,seat=i%4,outcome=o)
        a=[r(0,"loss"),r(1,"win"),r(2,"limit"),r(3,"draw")]
        b=[r(0,"win"),r(1,"loss"),r(2,"win"),r(3,"draw")]
        p=paired(a,b)
        self.assertEqual((p["n"],p["gained"],p["lost"],p["delta_pp"]),(3,1,1,0))
        self.assertLess(p["lo_pp"],0)
        self.assertGreater(p["hi_pp"],0)
