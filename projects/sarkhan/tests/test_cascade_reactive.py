import unittest
from projects.sarkhan.testboard_pilot import TestboardPilot


class CascadeReactiveTest(unittest.TestCase):
    def test_cascade_may_decline_reactive_spells(self):
        for spell in ('Mana Drain', 'Swan Song'):
            with self.subTest(spell=spell):
                t = TestboardPilot(seed=17)
                t.load_deck(['Island'] * 50 + ['Mountain'] * 49)
                t.library = ['Island', spell]
                t.cascade(10)
                self.assertIn(spell, t.library)
                self.assertNotIn(spell, t.hand)
                self.assertFalse(any(e.get('event') == 'cast' and e.get('card') == spell for e in t.log))
