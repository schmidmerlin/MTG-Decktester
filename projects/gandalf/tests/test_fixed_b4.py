import unittest
from projects.gandalf.run_fixed_b4 import GandalfB4, game, reference
import b4


class FixedB4Tests(unittest.TestCase):
    def test_repeatable_game(self):
        a=game(25200000,0,reference())
        b=game(25200000,0,reference())
        self.assertEqual(a,b)
        self.assertIn(a['outcome'],('win','loss','draw','limit'))

    def test_b4_opponent_plans_and_separate_boosts(self):
        seed=25200001
        t=GandalfB4(['pilot',*[b4.plan(seed,i)['kind'] for i in range(3)]],
                    seed=seed,config=b4.High.default_config())
        t.setup()
        t.load_deck(reference())
        self.assertEqual(set(t.plans),{1,2,3})
        t.round=1
        t.begin_round()
        t.start(1)
        self.assertEqual(t.players[1].turns,1)
        own=t.boosts
        t.finish()
        self.assertIs(t.boosts,own)
        self.assertIsInstance(t.boosts,dict)
