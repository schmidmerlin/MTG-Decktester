import unittest
from types import SimpleNamespace
import run_current
from aragorn_policy import spell_priority, expanded_priority, meddling_name, protect_permanent


class AragornDecisionTests(unittest.TestCase):
    def test_spell_priority_preserves_timing(self):
        self.assertEqual(spell_priority(SimpleNamespace(turn=1, hand=[]), 'Silence'), -10)
        self.assertEqual(spell_priority(SimpleNamespace(turn=3, hand=['a', 'b']), 'Silence'), 8)
        self.assertIsNone(spell_priority(SimpleNamespace(), 'Unknown'))

    def test_expanded_priority_uses_game_state(self):
        self.assertEqual(expanded_priority(SimpleNamespace(turn=2), 'Mana Vault'), 10)
        self.assertEqual(expanded_priority(SimpleNamespace(turn=6), 'Mana Vault'), 6)

    def test_named_card_and_protection_are_policy_choices(self):
        game = SimpleNamespace(table=SimpleNamespace(players=[
            SimpleNamespace(alive=True, archetype='pilot'),
            SimpleNamespace(alive=True, archetype='board')]), priority=lambda n: 2)
        self.assertEqual(meddling_name(game), 'Aurelia, the Warleader')
        self.assertTrue(protect_permanent(game, dict(token=False, n='Aragorn, the Uniter')))
        self.assertFalse(protect_permanent(game, dict(token=True, n='token')))

    def test_legacy_modes_and_testboard_choices(self):
        from aragorn_policy import galadriel_mode, testboard_priority, testboard_defense, counter_fallback
        self.assertEqual(galadriel_mode(SimpleNamespace(hand=['a']), {'draw'}), 'mana')
        self.assertIsNone(galadriel_mode(SimpleNamespace(hand=[]), {'draw', 'mana', 'counters'}))
        self.assertEqual(testboard_priority(SimpleNamespace(turn=3), "King T'Challa"), 9)
        self.assertEqual(testboard_defense(['Boros Charm', "Dovin's Veto"]), "Dovin's Veto")
        self.assertEqual(counter_fallback('spell', True)[0], 'Fierce Guardianship')
