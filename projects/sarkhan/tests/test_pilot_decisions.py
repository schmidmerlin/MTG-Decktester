import unittest

from projects.sarkhan.pilot import SarkhanPilot


class PilotDecisionsTest(unittest.TestCase):
    def setUp(self):
        self.t = SarkhanPilot(seed=137)
        self.t.load_deck(["Island"] * 50 + ["Mountain"] * 49)
        self.t.hand = []
        self.t.players[0].turns = 4
        self.t.phase = "main"

    def lands(self, count):
        for _ in range(count):
            self.t.play_land("Island")

    def test_islet_keeps_early_mana_then_cycles_with_surplus(self):
        self.t.play_land("Fiery Islet")
        self.lands(2)
        self.assertFalse(self.t.use_fiery_islet_late())
        self.lands(2)
        self.assertTrue(self.t.use_fiery_islet_late())
        self.assertNotIn("Fiery Islet", self.t.names())
        self.assertEqual(len(self.t.hand), 1)

    def test_islet_can_keep_four_with_replacement_land(self):
        self.t.play_land("Fiery Islet")
        self.lands(3)
        self.t.hand = ["Mountain"]
        self.assertTrue(self.t.use_fiery_islet_late())

    def test_remora_preserves_development_and_rejects_expensive_upkeep(self):
        self.lands(2)
        self.t.hand = ["Sol Ring"]
        self.assertFalse(self.t.keep_remora(2))
        self.assertTrue(self.t.keep_remora(1))
        self.assertFalse(self.t.keep_remora(4))
        self.assertFalse(any(p.tapped for p in self.t.pieces(0)))

    def test_remora_age_belongs_to_permanent(self):
        self.lands(3)
        first = self.t.put("Mystic Remora")
        first.age_counters = 3
        self.t.remove(first, "sacrifice", "test", 0)
        second = self.t.put("Mystic Remora")
        self.assertEqual(getattr(second, "age_counters", 0), 0)

    def test_upkeep_sacrifices_remora_when_development_is_blocked(self):
        self.lands(2)
        remora = self.t.put("Mystic Remora")
        remora.age_counters = 1
        self.t.hand = ["Sol Ring"]
        self.t.own_turn()
        self.assertIsNone(self.t.owner(remora))
        self.assertTrue(any(e["event"] == "remora_upkeep" and not e["paid"] for e in self.t.log))

    def test_spear_moves_to_better_ready_attacker(self):
        self.lands(4)
        old = self.t.put("Dragonlord's Servant")
        old.entered = 1
        spear = self.t.put("Shadowspear")
        self.t.permanent_effects(spear, "Shadowspear")
        self.assertTrue(self.t.equip_shadowspear())
        new = self.t.put("Goldspan Dragon")
        new.entered = 1
        self.assertTrue(self.t.equip_shadowspear())
        self.assertEqual(spear.attached_to, new.uid)
        self.assertNotIn("lifelink", old.traits)
        self.assertIn("lifelink", new.traits)
        self.assertFalse(self.t.equip_shadowspear())

    def test_spear_cannot_equip_in_combat(self):
        self.lands(2)
        self.t.put("Shadowspear")
        self.t.put("Goldspan Dragon").entered = 1
        self.t.phase = "combat"
        self.assertFalse(self.t.equip_shadowspear())

    def test_siege_chooses_temur_for_new_creatures(self):
        self.t.put("Dragonlord's Servant")
        siege = self.t.put("Frostcliff Siege")
        self.assertEqual(siege.siege_mode, "Temur")
        self.assertIn("haste", self.t.units(0)[0].traits)
        self.assertIn("trample", self.t.units(0)[0].traits)

    def test_siege_jeskai_draws_per_damaged_player_per_step(self):
        a = self.t.put("Dragonlord's Servant")
        a.entered = 1
        siege = self.t.put("Frostcliff Siege")
        self.assertEqual(siege.siege_mode, "Jeskai")
        self.assertNotIn("trample", a.traits)
        before = len(self.t.hand)
        self.t.after_damage_step(0, [(a, 1, 2), (a, 1, 1), (a, 2, 2)], 1, None)
        self.assertEqual(len(self.t.hand) - before, 2)

    def test_siege_does_not_draw_from_prevented_damage(self):
        a = self.t.put("Dragonlord's Servant")
        self.t.put("Frostcliff Siege").siege_mode = "Jeskai"
        before = len(self.t.hand)
        self.t.damage_prevented = lambda target: target == 1
        self.t.after_damage_step(0, [(a, 1, 2)], 1, None)
        self.assertEqual(len(self.t.hand), before)

    def test_jeskai_trigger_runs_on_real_combat_path(self):
        attacker = self.t.put("Dragonlord's Servant")
        attacker.entered = 1
        siege = self.t.put("Frostcliff Siege")
        self.assertEqual(siege.siege_mode, "Jeskai")
        for player in self.t.players:
            player.answers.clear()
        self.t.combat(0)
        self.assertTrue(any(e["event"] == "access" and e.get("source") == "Frostcliff Siege"
                            for e in self.t.log))

    def test_invasion_with_no_remaining_opponent(self):
        for player in self.t.players[1:]:
            player.alive = False
        battle = self.t.put("Invasion of Tarkir")
        self.t.permanent_effects(battle, "Invasion of Tarkir")
        self.assertIsNone(battle.protector)


if __name__ == "__main__":
    unittest.main()
