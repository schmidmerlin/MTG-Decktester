import unittest
from types import SimpleNamespace
from unittest.mock import Mock
from projects.gandalf.assault_pilot import AssaultPilot, ASSAULT

class AssaultTests(unittest.TestCase):
    def setUp(self):
        self.pilot = AssaultPilot.__new__(AssaultPilot)
        self.pilot.assault_phases = 0
        self.pilot.phase = "main"
        self.pilot.note = Mock()
        self.pilot.sync_mana_count = Mock()
        self.attacker = SimpleNamespace(attacked_turn=True, tapped=True, power=3)
        self.other = SimpleNamespace(attacked_turn=False, tapped=True, power=2)
        self.pilot.units = lambda *args: [self.attacker, self.other]

    def test_only_attacked_untap(self):
        self.pilot.resolve_spell(ASSAULT, None)
        self.assertFalse(self.attacker.tapped)
        self.assertTrue(self.other.tapped)
        self.assertEqual(self.pilot.assault_phases, 1)

    def test_nonmain_does_not_add_phases(self):
        self.pilot.phase = "combat"
        self.pilot.resolve_spell(ASSAULT, None)
        self.assertFalse(self.attacker.tapped)
        self.assertEqual(self.pilot.assault_phases, 0)

    def test_cast_waits_for_attack(self):
        self.assertIsNotNone(self.pilot.plan_spell(ASSAULT))
        self.attacker.attacked_turn = False
        self.assertIsNone(self.pilot.plan_spell(ASSAULT))
        self.attacker.attacked_turn = True
        self.pilot.phase = "combat"
        self.assertIsNone(self.pilot.plan_spell(ASSAULT))

    def test_real_cast_and_sol_ring_mana(self):
        from projects.gandalf.rules import GANDALF
        t = AssaultPilot(seed=24)
        t.initialize_effects()
        t.library = ["Island"] * 30
        t.fixture_library = t.library
        t.playable_exile = []
        t.command, t.command_casts, t.land_dropped = True, 0, False
        t.phase, t.window = "main", "postcombat"
        t.mana_pool = list("RRCC")
        t.put("Adeliz, the Cinder Wind").attacked_turn = True
        p = t.units(0)[0]
        p.tapped = True
        t.hand = [ASSAULT]
        self.assertTrue(t.cast_from_hand(ASSAULT))
        t.resolve_gandalf_triggers()
        self.assertFalse(p.tapped)
        self.assertEqual(t.assault_phases, 1)
        t.hand = ["Sol Ring"]
        t.mana_pool = ["C"]
        self.assertTrue(t.cast_permanent("Sol Ring"))
        t.resolve_gandalf_triggers()
        self.assertTrue(t.can_pay("{2}"))
        self.assertTrue(t.pay_cost("{2}"))
        self.assertFalse(t.can_pay("{1}"))

class CounterWindowTests(unittest.TestCase):
    def make_pilot(self):
        t = AssaultPilot(seed=24)
        t.initialize_effects()
        t.library = ["Island"] * 30
        t.fixture_library = t.library
        t.playable_exile = []
        t.command, t.command_casts, t.land_dropped = True, 0, False
        t.phase = "main"
        t.mana_pool = list("UUC")
        t.hand = ["Mana Sculpt"]
        return t

    def test_counter_requires_mana_and_waits_in_hand(self):
        t = self.make_pilot()
        self.assertTrue(t.hold_spell("Mana Sculpt"))
        t.mana_pool = []
        self.assertFalse(t.answer(0, "counter", "spell"))
        self.assertIn("Mana Sculpt", t.hand)

    def test_wizard_controls_delayed_mana(self):
        for wizard in (False, True):
            t = self.make_pilot()
            if wizard:
                t.put("Adeliz, the Cinder Wind")
            t.counter_context = (1, "commander")
            t.commander_cost = lambda i: 4
            self.assertTrue(t.answer(0, "counter", "commander"))
            self.assertEqual(getattr(t, "delayed_mana", 0), 4 if wizard else 0)
            self.assertIn("Mana Sculpt", t.graveyard)
            self.assertTrue(any(e.get("event") == "cast" and e.get("reason") == "response:commander"
                                for e in t.log))
