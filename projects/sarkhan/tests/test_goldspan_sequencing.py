import unittest

from projects.sarkhan.pilot import SarkhanPilot
from projects.sarkhan.testboard_pilot import TestboardPilot


class GoldspanSequencingTest(unittest.TestCase):
    def setUp(self):
        self.t = TestboardPilot(seed=137)
        self.t.load_deck(["Island"] * 50 + ["Mountain"] * 49)
        self.t.hand = []
        self.t.players[0].turns = 4
        self.t.phase = "main"
        self.t.active = 0
        self.t.counter_development = lambda *args: False

    def enter(self, name, **kwargs):
        p = self.t.put(name, **kwargs)
        self.t.permanent_effects(p, name)
        return p

    def test_goldspan_prioritised_with_original_sarkhan(self):
        self.enter("Sarkhan, Soul Aflame", commander=True)
        self.assertGreater(self.t.card_priority("Goldspan Dragon"),
                           self.t.card_priority("Ancient Copper Dragon"))

    def test_attack_income_casts_dragon_in_second_main(self):
        sarkhan = self.enter("Sarkhan, Soul Aflame", commander=True)
        goldspan = self.enter("Goldspan Dragon")
        self.assertEqual(self.t.dragon_name(sarkhan), "Goldspan Dragon")
        self.t.hand = ["Parapet Thrasher"]
        self.t.phase = "combat"
        self.t.after_attackers(0, [(sarkhan, 1), (goldspan, 2)])
        self.assertEqual(self.t.names().count("@Treasure"), 2)
        self.t.goldspan_postcombat()
        self.assertIn("Parapet Thrasher", self.t.names())
        self.assertEqual(self.t.names().count("@Treasure"), 0)

    def test_goldspan_cost_and_two_attack_treasures(self):
        self.enter("Sarkhan, Soul Aflame", commander=True)
        for land in ("Mountain", "Mountain", "Island", "Island"):
            self.t.play_land(land)
        self.t.hand = ["Goldspan Dragon"]
        self.assertTrue(self.t.cast_card("Goldspan Dragon"))
        self.assertTrue(all(p.tapped for p in self.t.pieces(0) if p.kind == "land"))
        sarkhan = next(p for p in self.t.pieces(0) if p.commander)
        goldspan = next(p for p in self.t.pieces(0) if p is not sarkhan
                        and self.t.dragon_name(p) == "Goldspan Dragon")
        self.t.after_attackers(0, [(sarkhan, 1), (goldspan, 2)])
        self.assertEqual(self.t.names().count("@Treasure"), 2)
        self.assertTrue(self.t.pay_symbols(("R", "R", "R", "R")))

    def test_no_postcombat_cast_without_goldspan_income(self):
        for _ in range(4):
            self.t.make_treasure()
        self.t.hand = ["Parapet Thrasher"]
        self.t.goldspan_postcombat()
        self.assertIn("Parapet Thrasher", self.t.hand)

    def test_discount_removed_during_copy_and_restored(self):
        self.enter("Sarkhan, Soul Aflame", commander=True)
        self.assertEqual(self.t.cost_reduction("Goldspan Dragon"), 1)
        self.enter("Goldspan Dragon")
        self.assertEqual(self.t.cost_reduction("Goldspan Dragon"), 0)
        self.t.cleanup_sarkhan()
        self.assertEqual(self.t.cost_reduction("Goldspan Dragon"), 1)


if __name__ == "__main__":
    unittest.main()
