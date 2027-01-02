import unittest

from projects.sarkhan.run_final import load_final, COMMANDER
from projects.sarkhan.run_exploratory import oracle
from projects.sarkhan.report import aggregate


class FinalListTest(unittest.TestCase):
    def test_final_list_is_legal_and_contains_selected_cards(self):
        deck = load_final()
        self.assertEqual(len(deck), 99)
        self.assertNotIn(COMMANDER, deck)
        self.assertIn('Lathliss, Dragon Queen', deck)
        self.assertNotIn('Kindred Discovery', deck)

    def test_report_uses_supplied_list(self):
        rows, outcomes = aggregate([{'outcome': 'win', 'events': []}],
                                   names=['Lathliss, Dragon Queen', COMMANDER], oracle=oracle())
        self.assertEqual({r['card'] for r in rows}, {'Lathliss, Dragon Queen', COMMANDER})
        self.assertEqual(outcomes['win'], 1)
