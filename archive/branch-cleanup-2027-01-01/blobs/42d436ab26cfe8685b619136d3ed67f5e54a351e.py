import sys
import unittest
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from game_path import game_class
from reference_adapter import diagnostic_scenario


class GamePathTests(unittest.TestCase):
    def test_land_cast_combat_and_end_step(self):
        game = diagnostic_scenario()
        self.assertEqual(game.commander_turn, 3)
        self.assertEqual(game.cmdcasts, 1)
        self.assertEqual(game.cd[0], 3)
        self.assertEqual(game.hp[1:], [39, 39])
        self.assertTrue(any(n == 'Zurgo Stormrender' for _, n in game.cast_log))

    def test_rocks_enable_earlier_commander(self):
        game = game_class()(['Plains', 'Mountain', 'Swamp'] * 12, 10)
        game.board.clear()
        game.hand = []
        game.turn = 1
        game.playland('Plains')
        game.hand = ['Sol Ring', 'Arcane Signet']
        game.mainphase()
        self.assertEqual([n for _, n in game.cast_log],
                         ['Sol Ring', 'Arcane Signet'])
        self.assertIsNone(game.commander_turn)
        game.turn = 2
        for p in game.board:
            p['tap'] = False
        game.playland('Mountain')
        game.mainphase()
        self.assertEqual(game.commander_turn, 2)

    def test_commander_tax(self):
        game = game_class()(['Plains', 'Mountain', 'Swamp'] * 12, 10)
        game.cmdcasts = 1
        self.assertEqual(game.cost_for('Zurgo Stormrender')[0], 2)


if __name__ == '__main__':
    unittest.main()
