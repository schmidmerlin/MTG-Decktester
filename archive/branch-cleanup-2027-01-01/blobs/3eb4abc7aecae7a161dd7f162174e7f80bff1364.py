import sys
import unittest
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from engine_support import land_game_class
from token_events import ZurgoEvents
from attack_events import ZurgoAttacks


class AttackEventsTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.Game = type('AttackTestGame', (ZurgoAttacks, ZurgoEvents, land_game_class()), {})

    def game(self):
        g = self.Game(['Plains', 'Mountain', 'Swamp'] * 12, 14)
        g.board.clear()
        g.turn = 3
        return g

    def test_mobilize_does_not_retrigger_on_attacking_tokens(self):
        g = self.game()
        z = g.addperm('Zurgo Stormrender')
        z['turn'] = 2
        g.addperm('Isshin, Two Heavens as One')
        g.z_declare([(z, 0)])
        tokens = [p for p in g.board if p['token']]
        self.assertEqual(len(tokens), 2)
        self.assertTrue(all(p['attacking'] and p['tap'] for p in tokens))
        g.z_end_step()
        self.assertEqual(g.hp, [38, 38, 38])

    def test_adeline_attacks_with_other_creature(self):
        g = self.game()
        g.addperm('Adeline, Resplendent Cathar')
        z = g.addperm('Zurgo Stormrender')
        z['turn'] = 2
        g.z_declare([(z, 1)])
        humans = [p for p in g.board if p.get('token') == 'Human']
        self.assertEqual(sorted(p['defender'] for p in humans), [0, 1, 2])

    def test_summoning_sickness_rejected_before_mutation(self):
        g = self.game()
        z = g.addperm('Zurgo Stormrender')
        with self.assertRaises(ValueError):
            g.z_declare([(z, 0)])
        self.assertFalse(z['tap'])


if __name__ == '__main__':
    unittest.main()
