"""Regression checks for the restored list and paired review fixtures."""
import unittest
from projects.gandalf.compare_aggro import lists
from projects.gandalf.run_b3 import deck
from projects.gandalf.audit import oracle


class ReviewLists(unittest.TestCase):
    def test_active_is_original(self):
        v = lists()
        self.assertEqual(deck()["Maindeck"], v["original"]["Maindeck"])
        self.assertNotEqual(v["v1"]["Maindeck"], v["original"]["Maindeck"])

    def test_variants_are_legal_and_singleton(self):
        data = oracle()
        for label, zones in lists().items():
            with self.subTest(variant=label):
                cards = zones["Maindeck"]
                self.assertEqual(len(cards), 99)
                self.assertEqual(len(cards)-len(set(cards)), int(label in ("v1", "candidate")))
                for name in cards:
                    self.assertEqual(data[name]["legalities"]["commander"], "legal")
                    self.assertFalse(set(data[name]["color_identity"]) - set("WUR"))

    def test_single_swaps_are_isolated(self):
        v = lists()
        original = set(v["original"]["Maindeck"])
        for label in ("swap1", "swap2", "swap3", "swap4"):
            self.assertEqual(len(original-set(v[label]["Maindeck"])), 1)
            self.assertEqual(len(set(v[label]["Maindeck"])-original), 1)
