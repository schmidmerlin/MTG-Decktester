import unittest
from projects.sarkhan.run_sequential_progressive import digest, next_pair, advance


class ProgressiveTest(unittest.TestCase):
    def test_next_step_uses_updated_deck(self):
        deck = ['weak', 'next', 'keep']
        ins, outs = ['strong', 'second'], ['weak', 'next', 'keep', 'strong']
        i, o, trial = next_pair(deck, ins, outs, set(), {digest(deck)})
        self.assertEqual((i, o), ('strong', 'weak'))
        i, o, trial = next_pair(trial, ins, outs, set(), {digest(deck), digest(trial)})
        self.assertEqual((i, o), ('second', 'next'))
        self.assertEqual(trial, ['strong', 'second', 'keep'])

    def test_positive_difference_advances_without_significance_gate(self):
        result, better = advance({'wins': [0]*10+[1]*10}, {'wins': [1]*11+[0]*9})
        self.assertTrue(better)
        self.assertFalse(result['confirmed'])

    def test_failed_pair_tries_next_out(self):
        deck = ['weak', 'next']
        pair = next_pair(deck, ['strong'], ['weak', 'next'],
                         {(digest(deck), 'strong', 'weak')}, {digest(deck)})
        self.assertEqual(pair[:2], ('strong', 'next'))
