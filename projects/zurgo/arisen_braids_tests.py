"""Deterministic game-path tests for Braids, Arisen Nightmare."""
import unittest
from projects.zurgo.sideboard_path_tests import table, mana, cast

NAME = 'Braids, Arisen Nightmare'


class ArisenBraidsTests(unittest.TestCase):
    def test_end_step_sacrifices_token_and_draws_per_refusal(self):
        t = table(NAME, bracket='B4')
        mana(t)
        self.assertTrue(cast(t, NAME))
        t.token('Warrior', 1, 1, ('red',), types=('Warrior',))
        t.add(1, 'unit', 2, 2)
        life = [p.life for p in t.players]
        hand = len(t.hand)
        t.active = 0
        t.finish()
        self.assertEqual(len(t.hand) - hand, 2)
        self.assertEqual(t.players[1].life, life[1])
        self.assertEqual(t.players[2].life, life[2] - 2)
        self.assertEqual(t.players[3].life, life[3] - 2)
        self.assertTrue(any(e['event'] == 'arisen_braids_sacrifice' for e in t.log))

    def test_no_trigger_on_opponent_end_step(self):
        t = table(NAME, bracket='B4')
        mana(t)
        self.assertTrue(cast(t, NAME))
        t.token('Warrior', 1, 1, ('red',), types=('Warrior',))
        t.active = 1
        t.finish()
        self.assertFalse(any(e['event'] == 'arisen_braids_sacrifice' for e in t.log))

    def test_multitype_artifact_creature_allows_either_type(self):
        t = table(NAME, bracket='B4')
        mana(t)
        self.assertTrue(cast(t, NAME))
        token = t.token('Treasure creature', 1, 1, (), types=())[0]
        token.card_types.add('artifact')
        t.add(1, 'mana_rock')
        t.add(2, 'unit', 2, 2)
        t.active = 0
        t.finish()
        self.assertEqual(sum(e['event'] == 'arisen_braids_payoff' for e in t.log), 1)

    def test_decline_without_expendable_permanent(self):
        t = table(NAME, bracket='B4')
        for land in ('Swamp#1', 'Swamp#2', 'Mountain#1'):
            t.land_play(land)
        self.assertTrue(cast(t, NAME))
        t.active = 0
        t.finish()
        self.assertFalse(any(e['event'] == 'arisen_braids_sacrifice' for e in t.log))


if __name__ == '__main__':
    unittest.main()
