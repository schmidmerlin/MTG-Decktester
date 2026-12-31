"""Pilot checks for the seven proposed B4 swap candidates."""
import unittest

from projects.zurgo.sideboard_path_tests import table, mana


class ShortlistImplementationTests(unittest.TestCase):
    def test_jeska_uses_mana_to_unlock_a_spell(self):
        t = table("Jeska's Will", 'Aggravated Assault')
        t.floating = list('RRR')
        t.sync_mana()
        t.players[1].stock = 5
        t.hand = ["Jeska's Will#1", 'Aggravated Assault#1']
        self.assertTrue(t.cast_action("Jeska's Will#1"))
        self.assertGreaterEqual(t.floating.count('R'), 5)
        self.assertTrue(t.cast_action('Aggravated Assault#1'))

    def test_jeska_uses_cards_without_mana_payoff(self):
        t = table("Jeska's Will")
        t.floating = list('RRR')
        t.sync_mana()
        t.players[1].stock = 5
        t.hand = ["Jeska's Will#1"]
        self.assertTrue(t.cast_action("Jeska's Will#1"))
        self.assertTrue(any(e['event'] == 'cast' and e.get('mode') == 'cards' for e in t.log))

    def test_jeska_uses_both_with_commander(self):
        t = table("Jeska's Will")
        t.floating = list('RRRRRR')
        t.sync_mana()
        t.players[1].stock = 5
        t.hand = [t.cmd, "Jeska's Will#1"]
        mana(t)
        self.assertTrue(t.cast_action(t.cmd))
        self.assertTrue(t.cast_action("Jeska's Will#1"))
        self.assertTrue(any(e['event'] == 'cast' and e.get('mode') == 'both' for e in t.log))
