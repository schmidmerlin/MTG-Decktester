import unittest
from projects.gandalf.throughput_round2 import reference, plan, REFERENCE
from projects.gandalf.pool_review import legal_deck


class RoundTwoTests(unittest.TestCase):
    def test_reference_preserves_all_removed_as_candidates(self):
        ref = reference()
        self.assertEqual(len(ref["main"]), 99)
        self.assertEqual(len(ref["pool"]), 22)
        self.assertTrue(legal_deck(ref["main"]))
        self.assertTrue({r["card"] for r in ref["removed"]} <= set(ref["pool"]))
        self.assertFalse({r["card"] for r in ref["cut_candidates"]} & set(ref["pool"]))

    def test_balanced_legal_three_swaps(self):
        z, variants = plan(20270101)
        for v in variants:
            self.assertEqual(len(v["added"]), 3)
            self.assertEqual(len(v["removed"]), 3)
            self.assertTrue(legal_deck([n for n in z["Maindeck"] if n not in v["removed"]] + v["added"]))
        from collections import Counter
        self.assertEqual(set(Counter(n for v in variants for n in v["added"]).values()), {3})

    def test_naru_copy_loop_terminates(self):
        from unittest.mock import patch
        from projects.gandalf.throughput_loop_policy import LoopSafePilot
        from projects.gandalf.throughput_round2 import runner
        z, variants = plan(20270101)
        v = variants[13]
        deck = dict(z, Maindeck=[n for n in z["Maindeck"] if n not in v["removed"]] + v["added"])
        with patch.object(runner.run_b3, "deck", return_value=deck):
            game = runner.run_b3.game(1000448, 0, LoopSafePilot)
        self.assertTrue(any(e["event"] == "copy_retarget" for e in game["events"]))
        self.assertIn(game["outcome"], ("win", "loss", "draw", "limit"))
