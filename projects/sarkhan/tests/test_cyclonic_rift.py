"""Deterministic checks for Rift timing, targeting and mana on the Sarkhan path."""
import unittest

from projects.sarkhan.pilot import SarkhanPilot


class CyclonicRiftTest(unittest.TestCase):
    def table(self, lands=7):
        t = SarkhanPilot(seed=43)
        t.load_deck(["Island"] * 50 + ["Mountain"] * 49)
        t.hand = ["Cyclonic Rift"]
        for _ in range(lands):
            t.play_land("Island")
        return t

    def test_small_targets_held_on_own_turn_and_end_step(self):
        t = self.table()
        t.add(1, "mana_rock")
        t.add(2, "mana_rock")
        self.assertFalse(t.rift_main_worthy())
        self.assertFalse(t.rift_overload_window(0, "end_step"))
        self.assertFalse(t.rift_overload_window(1, "end_step"))
        self.assertIn("Cyclonic Rift", t.hand)

    def test_end_step_overload_bounces_all_opposing_nonlands(self):
        t = self.table()
        a = t.add(1, "unit", 5, 5, ("hexproof",))
        b = t.add(2, "engine")
        land = t.add(1, "land")
        own = t.add(0, "unit", 3, 3)
        self.assertFalse(t.legal(a, "bounce", 0))
        self.assertTrue(t.rift_overload_window(1, "end_step"))
        self.assertIsNone(t.owner(a))
        self.assertIsNone(t.owner(b))
        self.assertEqual(t.owner(land), 1)
        self.assertEqual(t.owner(own), 0)
        self.assertIn("Cyclonic Rift", t.graveyard)

    def test_no_overload_without_mana_or_blue(self):
        t = self.table(6)
        t.add(1, "unit", 8, 8)
        self.assertFalse(t.rift_overload_window(1, "end_step"))
        self.assertIn("Cyclonic Rift", t.hand)
        t = self.table(0)
        for _ in range(7):
            t.play_land("Mountain")
        t.add(1, "unit", 8, 8)
        self.assertFalse(t.rift_overload_window(1, "end_step"))

    def test_normal_response_requires_important_legal_target(self):
        t = self.table(2)
        low = t.add(1, "unit", 2, 2)
        t.response_target = low
        self.assertFalse(t.answer(0, "remove", "combat"))
        high = t.add(1, "unit", 8, 8)
        t.response_target = high
        self.assertTrue(t.answer(0, "remove", "combat"))
        self.assertNotIn("Cyclonic Rift", t.hand)
        t = self.table(2)
        t.response_target = t.add(1, "unit", 8, 8, ("hexproof",))
        self.assertFalse(t.answer(0, "remove", "combat"))

    def test_combo_attempt_and_lethal_attacker_allow_single(self):
        t = self.table(2)
        for _ in range(3):
            part = t.add(1, "part")
        t.response_target = part
        self.assertTrue(t.answer(0, "remove", "combo"))
        t = self.table(2)
        t.players[0].life = 3
        t.response_target = t.add(1, "unit", 3, 3)
        self.assertTrue(t.answer(0, "remove", "combat"))

    def test_reserve_mana_and_early_combat_window(self):
        t = self.table()
        t.add(1, "unit", 8, 8)
        self.assertTrue(t.rift_reserve_blocks("Arcane Signet"))
        self.assertFalse(t.rift_overload_window(1, "before_combat"))
        t.players[0].life = 5
        attacker = t.units(1)[0]
        attacker.entered = -1
        self.assertTrue(t.rift_overload_window(1, "before_combat"))
        self.assertIsNone(t.owner(attacker))

    def test_signet_can_help_pay_overload(self):
        t = self.table(6)
        t.put("Izzet Signet")
        t.add(1, "unit", 8, 8)
        self.assertIsNotNone(t.payment("Cyclonic Rift", alternate="{6}{U}"))
        self.assertTrue(t.rift_overload_window(1, "end_step"))


if __name__ == "__main__":
    unittest.main()
