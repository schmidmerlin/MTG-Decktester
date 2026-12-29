import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from engine_support import land_game_class


class LandIntegrationTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.Game = land_game_class()

    def game(self):
        g = self.Game(['Plains', 'Swamp', 'Mountain'] * 12, 33)
        g.board.clear()
        g.hand.clear()
        g.lib = ['Blood Crypt', 'Savai Triome', 'Plains']
        g.life = 40
        return g

    def test_fetch_pays_life_and_shock_enters_untapped(self):
        g = self.game()
        g.lib = ['Blood Crypt']
        g.playland('Bloodstained Mire')
        self.assertEqual(g.life, 37)
        self.assertEqual(g.board[0]['n'], 'Blood Crypt')
        self.assertFalse(g.board[0]['tap'])
        self.assertNotIn('Blood Crypt', g.lib)

    def test_fetch_cannot_find_untyped_land(self):
        g = self.game()
        g.lib = ['Plains']
        g.playland('Bloodstained Mire')
        self.assertEqual(g.board, [])
        self.assertEqual(g.life, 40)

    def test_verge_and_arena_use_land_types(self):
        g = self.game()
        g.playland('Savai Triome')
        self.assertTrue(g.board[-1]['tap'])
        g.playland('Arena of Glory')
        self.assertFalse(g.board[-1]['tap'])
        g.playland('Blazemire Verge')
        self.assertEqual(set(g.land_options(g.board[-1])[0]), set('BR'))

    def test_pool_does_not_produce_itself(self):
        g = self.game()
        g.playland('Reflecting Pool')
        self.assertEqual(g.land_options(g.board[-1])[0], [])
        g.playland('Plains')
        self.assertEqual(set(g.land_options(g.board[0])[0]), {'W'})

    def test_modal_land_and_mana_payment(self):
        g = self.game()
        g.playland('Fell the Profane')
        self.assertEqual(g.life, 37)
        self.assertTrue(g.board[-1]['land'])
        g.playland('Malakir Rebirth')
        self.assertTrue(g.board[-1]['tap'])
        g.playland('Plains')
        plan = g.payment('Zurgo Stormrender')
        self.assertIsNone(plan)
        g.playland('Mountain')
        plan = g.payment('Zurgo Stormrender')
        self.assertIsNotNone(plan)
        g.pay(plan)
        self.assertTrue(g.board[-1]['tap'])

    def test_conditional_entry(self):
        g = self.game()
        g.playland('Arena of Glory')
        self.assertTrue(g.board[-1]['tap'])
        g.playland('Minas Tirith')
        self.assertTrue(g.board[-1]['tap'])
        g.addperm('Zurgo Stormrender')
        g.playland('Minas Tirith')
        self.assertFalse(g.board[-1]['tap'])


if __name__ == '__main__':
    unittest.main()
