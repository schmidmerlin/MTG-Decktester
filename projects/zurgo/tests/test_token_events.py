import sys
import unittest
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from engine_support import land_game_class
from token_events import ZurgoEvents, MOBILIZED, TREASURE


class TokenEventsTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.Game = type('TokenTestGame', (ZurgoEvents, land_game_class()), {})

    def game(self):
        g = self.Game(['Plains', 'Mountain', 'Swamp'] * 12, 7)
        g.board.clear()
        g.hand.clear()
        g.lib = ['Plains'] * 40
        g.turn = 3
        g.addperm('Zurgo Stormrender')
        return g

    def test_attacking_departure_draws(self):
        g = self.game()
        token = g.z_create(MOBILIZED)[0]
        g.z_leave([token], sacrifice=True)
        self.assertEqual(len(g.hand), 1)
        self.assertEqual(g.hp, [40, 40, 40])

    def test_delayed_sacrifice_drains(self):
        g = self.game()
        g.z_create(MOBILIZED)
        g.z_end_step()
        self.assertEqual(g.hp, [39, 39, 39])
        self.assertEqual(g.hand, [])

    def test_recon_changes_departure_and_requires_enchantment(self):
        g = self.game()
        token = g.z_create(MOBILIZED)[0]
        with self.assertRaises(ValueError):
            g.z_recon(token)
        g.addperm('Reconnaissance')
        g.z_recon(token)
        self.assertFalse(token['tap'])
        self.assertEqual(g.pool, [])
        g.z_leave([token], sacrifice=True)
        self.assertEqual(g.hp, [39, 39, 39])

    def test_doublers_and_noncreature_tokens(self):
        g = self.game()
        g.addperm('Mondrak, Glory Dominus')
        tokens = g.z_create(MOBILIZED)
        self.assertEqual(len(tokens), 2)
        treasure = g.z_create(TREASURE)[0]
        g.z_leave([treasure], sacrifice=True)
        self.assertEqual(g.hp, [40, 40, 40])
        self.assertEqual(len(g.hand), 0)

    def test_simultaneous_zurgo_departure_uses_last_known_board(self):
        g = self.game()
        token = g.z_create(MOBILIZED)[0]
        zurgo = g.permanents('Zurgo Stormrender')[0]
        g.z_leave([zurgo, token])
        self.assertEqual(len(g.hand), 1)

    def test_plunderer_requires_death(self):
        g = self.game()
        g.addperm('Pitiless Plunderer')
        token = g.z_create(MOBILIZED)[0]
        g.z_leave([token], destination='exile')
        self.assertFalse(any(p.get('token') == 'Treasure' for p in g.board))
        token = g.z_create(MOBILIZED)[0]
        g.z_leave([token], sacrifice=True)
        self.assertTrue(any(p.get('token') == 'Treasure' for p in g.board))

    def test_sacrifice_outlets_pay_distinct_costs(self):
        g = self.game()
        g.playland('Phyrexian Tower')
        tower = g.board[-1]
        token = g.z_create(MOBILIZED)[0]
        g.z_sacrifice(tower, token)
        self.assertEqual(g.pool, list('BB'))
        self.assertTrue(tower['tap'])
        token = g.z_create(MOBILIZED)[0]
        with self.assertRaises(ValueError):
            g.z_sacrifice(tower, token)
        self.assertIn(token, g.board)

    def test_mayhem_and_bombardment_have_separate_damage(self):
        g = self.game()
        bombardment = g.addperm('Goblin Bombardment')
        g.addperm('Mayhem Devil')
        token = g.z_create(MOBILIZED)[0]
        g.z_sacrifice(bombardment, token, target=1)
        self.assertEqual(g.hp, [39, 39, 40])
        self.assertEqual(len(g.hand), 1)

    def test_warren_cannot_sacrifice_itself(self):
        g = self.game()
        warren = g.addperm('Warren Soultrader')
        with self.assertRaises(ValueError):
            g.z_sacrifice(warren, warren)
        token = g.z_create(MOBILIZED)[0]
        g.z_sacrifice(warren, token)
        self.assertEqual(g.life, 39)
        self.assertTrue(any(p.get('token') == 'Treasure' for p in g.board))


if __name__ == '__main__':
    unittest.main()
