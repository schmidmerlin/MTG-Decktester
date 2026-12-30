"""Targetability and timing checks for the Zurgo opponent representation."""
import unittest
from .sideboard_path_tests import table, mana
from .opponent_representation import BLUE_PROFILES
from profile_answers import BLUE, COUNTERS, WIPES


class OpponentRepresentationTests(unittest.TestCase):
    def test_autonomous_blast_prefers_valuable_blue_target(self):
        for bracket in ('B3', 'B4'):
            for blast in ('Pyroblast', 'Red Elemental Blast'):
                t = table(blast, bracket=bracket)
                mana(t)
                white = t.add(1, 'unit', 5, 5, ('white',))
                blue = t.add(2, 'engine', traits=('blue',))
                t.hand.append(blast + '#1')
                self.assertTrue(t.cast_action(blast + '#1'))
                self.assertEqual(t.owner(white), 1)
                self.assertIsNone(t.owner(blue))

    def test_blue_piece_is_targetable_and_leaves_zone(self):
        for bracket in ('B3', 'B4'):
            t = table('Pyroblast', 'Red Elemental Blast', bracket=bracket)
            mana(t)
            x = t.add(1, 'unit', 3, 3, ('blue',))
            c = x.opponent_card
            self.assertIn('U', c.colors)
            self.assertIn(c, t.spell_candidates('Red Elemental Blast'))
            t.hand.append('Red Elemental Blast#1')
            self.assertTrue(t.cast_action('Red Elemental Blast#1', target=c))
            self.assertIsNone(t.owner(x))
            self.assertEqual(c.zone, 'graveyard')
            self.assertNotIn(c, t.spell_candidates('Red Elemental Blast'))

    def test_nonblue_and_hexproof_targets(self):
        t = table('Pyroblast', 'Red Elemental Blast')
        x = t.add(1, 'unit', 3, 3, ('red',))
        self.assertNotIn(x.opponent_card, t.spell_candidates('Red Elemental Blast'))
        self.assertIn(x.opponent_card, t.spell_candidates('Pyroblast'))
        x.traits += ('hexproof',)
        self.assertNotIn(x.opponent_card, t.spell_candidates('Pyroblast'))

    def test_named_blue_removal_can_be_stopped(self):
        t = table('Pyroblast')
        mana(t)
        t.hand.append('Pyroblast#1')
        self.assertFalse(t.named_opponent_action(1, BLUE[0], 'remove', respond=True))
        self.assertNotIn('Pyroblast#1', t.hand)
        self.assertEqual(t.opponent_cards[-1].zone, 'graveyard')

    def test_nonblue_and_uncounterable_wipes_resolve(self):
        t = table('Pyroblast')
        mana(t)
        t.hand.append('Pyroblast#1')
        self.assertTrue(t.named_opponent_action(1, WIPES['W'][0], 'wipe', respond=True))
        verdict = next(s for s in WIPES['WU'] if s.name == 'Supreme Verdict')
        self.assertTrue(t.named_opponent_action(1, verdict, 'wipe', respond=True))
        self.assertEqual(t.opponent_cards[-1].colors, frozenset(('W', 'U')))
        self.assertIn('Pyroblast#1', t.hand)

    def test_counter_and_blue_sorcery_colors(self):
        t = table('Red Elemental Blast')
        mana(t)
        t.hand.append('Red Elemental Blast#1')
        self.assertFalse(t.named_opponent_action(1, COUNTERS[0], 'counter', respond=True))
        self.assertTrue(t.named_opponent_action(1, WIPES['WU'][1], 'wipe'))
        self.assertEqual(t.opponent_cards[-1].colors, frozenset(('W',)))
        self.assertEqual(t.opponent_cards[-1].types, frozenset(('Sorcery',)))


if __name__ == '__main__':
    unittest.main()
