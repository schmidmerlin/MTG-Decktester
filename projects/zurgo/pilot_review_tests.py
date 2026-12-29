import unittest
from .full_tests import table, land, permanent


class PilotReviewTests(unittest.TestCase):
    def test_redirect_does_not_reserve_blanket_protection(self):
        t = table()
        permanent(t, 'Zurgo Stormrender')
        for n in ('Mountain', 'Plains', 'Swamp'):
            land(t, n)
        t.hand = ['Deflecting Swat#1']
        self.assertTrue(t.preserves_response('{R}{W}{B}'))

    def test_paid_protection_requires_usable_mana(self):
        t = table()
        permanent(t, 'Zurgo Stormrender')
        for n in ('Mountain', 'Plains', 'Swamp'):
            land(t, n)
        t.hand = ['Boros Charm#1']
        self.assertFalse(t.preserves_response('{R}{W}{B}'))
        self.assertTrue(t.preserves_response('{B}'))

    def test_free_protection_does_not_hold_mana(self):
        t = table()
        permanent(t, 'Zurgo Stormrender')
        land(t, 'Mountain')
        t.hand = ['Flawless Maneuver#1']
        self.assertTrue(t.preserves_response('{R}'))

    def test_attack_payoff_and_engine_preservation(self):
        t = table()
        z = permanent(t, 'Zurgo Stormrender')
        engine = permanent(t, 'Esper Sentinel')
        self.assertEqual(t.attack_willingness(0, z), 100)
        self.assertLess(t.attack_willingness(0, engine), 100)
