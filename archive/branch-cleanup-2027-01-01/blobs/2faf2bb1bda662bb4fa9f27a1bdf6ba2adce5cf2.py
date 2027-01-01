import sys
import unittest
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from game_path import game_class
from policy import ENGINE_PIECES


class EnginePieces(unittest.TestCase):
    def board(self):
        g = game_class()(['Plains', 'Mountain', 'Swamp'] * 12, 7)
        g.board.clear()
        g.hand = []
        g.turn = 5
        for n in ['Plains', 'Mountain', 'Swamp'] * 3:
            g.playland(n)
        return g

    def test_each_piece_can_be_cast_and_enters(self):
        for name in ENGINE_PIECES:
            with self.subTest(card=name):
                g = self.board()
                g.hand = [name]
                plan = g.payment(name)
                self.assertIsNotNone(plan)
                g.cast(name, plan)
                self.assertTrue(g.has(name))
                self.assertNotIn(name, g.hand)

    def test_purphoros_entry_and_doubler(self):
        g = self.board()
        for name in ['Purphoros, God of the Forge', 'Mondrak, Glory Dominus']:
            for p in g.board:
                p['tap'] = False
            g.hand = [name]
            g.cast(name, g.payment(name))
        from token_events import MOBILIZED
        before = g.hp[:]
        tokens = g.z_create(MOBILIZED)
        self.assertEqual(len(tokens), 2)
        self.assertEqual(g.hp, [hp - 4 for hp in before])

    def test_adeline_power_tracks_board(self):
        g = self.board()
        name = 'Adeline, Resplendent Cathar'
        g.hand = [name]
        g.cast(name, g.payment(name))
        p = g.permanents(name)[0]
        self.assertEqual(g.effective_power(p), 1)
        from token_events import MOBILIZED
        g.z_create(MOBILIZED)
        self.assertEqual(g.effective_power(p), 2)

    def test_sacrifice_outlet_creates_mana(self):
        g = self.board()
        name = "Ashnod's Altar"
        g.hand = [name]
        g.cast(name, g.payment(name))
        from token_events import MOBILIZED
        victim = g.z_create(MOBILIZED)[0]
        g.z_sacrifice(g.permanents(name)[0], victim)
        self.assertEqual(g.pool, list('CC'))


if __name__ == '__main__':
    unittest.main()
