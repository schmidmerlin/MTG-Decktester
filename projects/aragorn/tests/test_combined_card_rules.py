import unittest
from types import SimpleNamespace
from unittest.mock import patch
import run_combined_exploratory
import combined_card_rules as rules


class TutorTests(unittest.TestCase):
    def test_top_tutor_shuffles_then_puts_target_on_top(self):
        g = SimpleNamespace(lib=["Sol Ring", "Forest"], r=__import__("random").Random(1),
                            priority=lambda n: 1, board=[], logx=__import__('collections').defaultdict(__import__('collections').Counter))
        with patch.object(rules.sim, "mv", return_value=1):
            rules.resolve_tutor(g, "Enlightened Tutor")
        self.assertEqual(g.lib[-1], "Sol Ring")
        self.assertEqual(set(g.lib), {"Sol Ring", "Forest"})

    def test_gamble_discards_one_after_search(self):
        hand, grave, accesses = ["Forest"], [], []
        g = SimpleNamespace(lib=["Sol Ring"], hand=hand, grave=grave, board=[],
                            r=__import__("random").Random(1),
                            priority=lambda n: 1, access=lambda n, s: accesses.append((n,s)), logx=__import__('collections').defaultdict(__import__('collections').Counter))
        with patch.object(rules.sim, "mv", return_value=1):
            rules.resolve_tutor(g, "Gamble")
        self.assertEqual(len(hand), 1)
        self.assertEqual(len(grave), 1)
        self.assertEqual(set(hand + grave), {"Forest", "Sol Ring"})
        self.assertEqual(accesses, [("Sol Ring", "tutor")])

    def test_shared_tutor_accepts_another_decks_choice(self):
        from top_spell_tutor_rules import resolve_tutor
        from collections import Counter, defaultdict
        from random import Random
        g = SimpleNamespace(lib=["Sol Ring", "Forest"], r=Random(2),
                            logx=defaultdict(Counter))
        def choose(game, choices):
            self.assertEqual(choices, ["Sol Ring"])
            return choices[0]
        resolve_tutor(g, "Enlightened Tutor", choose, lambda game: [])
        self.assertEqual(g.lib[-1], "Sol Ring")
        self.assertEqual(g.logx["tutor"]["Enlightened Tutor"], 1)

    def test_empty_search(self):
        g = SimpleNamespace(lib=[], r=__import__("random").Random(1), board=[])
        self.assertTrue(rules.resolve_tutor(g, "Worldly Tutor"))
        self.assertEqual(g.lib, [])
