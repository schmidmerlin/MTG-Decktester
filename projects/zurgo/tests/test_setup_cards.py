import sys
import unittest
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from game_path import game_class


class SetupCards(unittest.TestCase):
    def check_rock(self, name, lands, expected):
        g = game_class()(['Plains', 'Mountain', 'Swamp'] * 12, 7)
        g.board.clear()
        g.hand = [name]
        g.turn = 3
        for land in lands:
            g.playland(land)
        g.mainphase()
        rock = g.permanents(name)[0]
        self.assertIn([3, name], g.cast_log)
        options = next(opts for p, opts, _ in g.sources('Zurgo Stormrender') if p is rock)
        self.assertEqual(set(options), set(expected))
        self.assertTrue(any(p is rock for p, _, _ in g.sources('Zurgo Stormrender')))
        rock['tap'] = True
        self.assertFalse(any(p is rock for p, _, _ in g.sources('Zurgo Stormrender')))

    def test_sol_ring(self):
        self.check_rock('Sol Ring', ['Plains'], ['CC'])

    def test_arcane_signet(self):
        self.check_rock('Arcane Signet', ['Plains', 'Mountain'], 'WBR')

    def test_talisman_conviction(self):
        self.check_rock('Talisman of Conviction', ['Plains', 'Mountain'], 'CRW')

    def test_talisman_hierarchy(self):
        self.check_rock('Talisman of Hierarchy', ['Plains', 'Swamp'], 'CWB')

    def test_talisman_colored_payment_deals_damage(self):
        g = game_class()(['Plains', 'Mountain', 'Swamp'] * 12, 7)
        g.board.clear()
        g.hand = ['Talisman of Conviction']
        g.turn = 2
        g.playland('Plains')
        g.playland('Mountain')
        g.mainphase()
        for p in g.board:
            p['tap'] = p['n'] != 'Talisman of Conviction'
        before = g.life
        plan = g.payment('Stadium Headliner')
        self.assertIsNotNone(plan)
        g.pay(plan)
        self.assertEqual(g.life, before - 1)

    def test_rising_haste_and_legendary_bonus(self):
        g = game_class()(['Plains', 'Mountain', 'Swamp'] * 12, 7)
        g.board.clear()
        g.hand = ['Rising of the Day']
        g.turn = 3
        for land in ['Plains', 'Mountain', 'Swamp'] * 5:
            g.playland(land)
        g.mainphase()
        z = g.permanents('Zurgo Stormrender')[0]
        self.assertTrue(g.z_ready(z))
        self.assertEqual(g.effective_power(z), 4)

    def test_warleader_buff_and_crescendo(self):
        g = game_class()(['Plains', 'Mountain', 'Swamp'] * 12, 7)
        g.board.clear()
        g.hand = ["Warleader's Call", 'Grand Crescendo']
        g.turn = 3
        for land in ['Plains', 'Mountain', 'Swamp'] * 5:
            g.playland(land)
        g.mainphase()
        z = g.permanents('Zurgo Stormrender')[0]
        self.assertEqual(g.effective_power(z), 4)
        self.assertEqual(g.effective_toughness(z), 4)
        self.assertIn([3, 'Grand Crescendo'], g.cast_log)
        self.assertTrue(z.get('indestructible'))
