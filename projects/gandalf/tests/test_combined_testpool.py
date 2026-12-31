import json
import unittest
from projects.gandalf.build_combined_testpool import build, HERE, SELECTED, INTERACTION
from projects.gandalf.run_fixed_baseline import reference


class CombinedPoolTests(unittest.TestCase):
    def test_saved_pool_matches(self):
        pool=build()
        self.assertEqual(pool,json.loads((HERE/"combined_testpool.json").read_text()))
        names=[r["card"] for r in pool["cards"]]
        self.assertEqual(len(names),len(set(names)))
        self.assertFalse(set(names)&set(reference()))
        self.assertTrue(set(SELECTED+INTERACTION)<=set(names))
        self.assertEqual(sum(r["game_changer"] for r in pool["cards"]),5)
