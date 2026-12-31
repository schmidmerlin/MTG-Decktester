import unittest
from projects.gandalf.mentor_experiment import MentorPilot, MENTOR
from projects.gandalf.tests.test_pool_cards import fixture


class MentorTests(unittest.TestCase):
    def test_noncreature_cast_creates_monk_and_prowess(self):
        t = MentorPilot(seed=24)
        f = fixture()
        t.initialize_effects()
        t.library = list(f.library)
        t.fixture_library = t.library
        t.mana_pool = list("WURC" * 10)
        t.phase = "main"
        m = t.put(MENTOR)
        t.hand = ["Stock Up", "Frantic Search"]
        self.assertTrue(t.cast_from_hand("Stock Up", free=True))
        t.resolve_gandalf_triggers()
        monks = [p for p in t.units(0) if getattr(p, "mentor_monk", False)]
        self.assertEqual(len(monks), 1)
        self.assertEqual((m.power, monks[0].power), (3, 1))
        self.assertTrue(t.cast_from_hand("Frantic Search", free=True))
        t.resolve_gandalf_triggers()
        self.assertEqual((m.power, monks[0].power), (4, 2))
        self.assertEqual(sum(getattr(p, "mentor_monk", False) for p in t.units(0)), 2)

    def test_wizardcycling_preserves_counter_mana(self):
        t = fixture()
        t.hand = ["Step Through", "Arcane Denial"]
        t.library = ["Adeliz, the Cinder Wind"]
        t.mana_pool = ["U", "C"]
        self.assertFalse(t.cycle_step_through())

    def test_wizardcycling_defers_to_useful_spell(self):
        t = fixture()
        t.hand = ["Step Through", "Stock Up"]
        t.library = ["Adeliz, the Cinder Wind"]
        self.assertFalse(t.cycle_step_through())
