import unittest
from projects.sarkhan.pilot import SarkhanPilot


class CardInteractions(unittest.TestCase):
    def setUp(self):
        self.t = SarkhanPilot(seed=14)
        self.t.load_deck(["Island"] * 50 + ["Mountain"] * 49)

    def enter(self, name):
        p = self.t.put(name, chosen_type="Dragon")
        self.t.permanent_effects(p, name)
        return p

    def test_tempest_and_scourge_damage(self):
        t = self.t
        self.enter("Dragon Tempest")
        before = sum(t.players[i].life for i in t.live() if i)
        self.enter("Scourge of Valkas")
        after = sum(t.players[i].life for i in t.live() if i)
        self.assertEqual(before - after, 2)

    def test_twinflame_doubles_damage(self):
        self.enter("Twinflame Tyrant")
        source = self.enter("Smaug the Magnificent")
        before = self.t.players[1].life
        self.t.deal(source, 1, 3)
        self.assertEqual(before - self.t.players[1].life, 6)

    def test_reflections_copies_creature_spell(self):
        t = self.t
        self.enter("Reflections of Littjara")
        t.hand = ["Ganax, Astral Hunter"]
        for _ in range(6):
            t.play_land("Mountain")
        self.assertTrue(t.cast_card("Ganax, Astral Hunter"))
        self.assertEqual(t.names().count("Ganax, Astral Hunter"), 1)
        self.assertEqual(t.names().count("@Treasure"), 3)

    def test_molten_echoes_only_copies_nontokens(self):
        t = self.t
        self.enter("Molten Echoes")
        self.enter("Goldspan Dragon")
        self.assertEqual(t.names().count("Goldspan Dragon"), 2)

    def test_magda_tutor_moves_card_to_battlefield(self):
        t = self.t
        self.enter("Magda, Brazen Outlaw")
        for _ in range(5):
            t.make_treasure()
        t.library = ["Goldspan Dragon"]
        self.assertTrue(t.magda_tutor())
        self.assertIn("Goldspan Dragon", t.names())
        self.assertNotIn("Goldspan Dragon", t.hand)
        self.assertTrue(any(e["event"] == "tutor_board" for e in t.log))

    def test_dragonhawk_exile_and_end_damage_scheduled(self):
        t = self.t
        t.library = ["Island"] * 10
        self.enter("Dragonhawk, Fate's Tempest")
        self.assertTrue(t.pending_end)
        self.assertEqual(len(t.exile), 1)
        self.assertEqual(t.pending_end[0][0], "Dragonhawk")

    def test_throne_adds_dragon_trigger(self):
        t = self.t
        self.enter("Roaming Throne")
        self.enter("Ganax, Astral Hunter")
        self.assertEqual(t.names().count("@Treasure"), 2)

    def test_blasphemous_act_hits_both_sides(self):
        t = self.t
        mine = self.enter("Goldspan Dragon")
        enemy = t.add(1, "unit", 2, 2)
        t.resolve_spell("Blasphemous Act")
        self.assertIsNone(t.owner(mine))
        self.assertIsNone(t.owner(enemy))

    def test_bonehoard_upkeep_land_and_nonland(self):
        t = self.t
        self.enter("Bonehoard Dracosaur")
        t.library = ["Island", "Goldspan Dragon"]
        t.upkeep_cards()
        self.assertEqual(len(t.exile), 2)
        self.assertIn("@Treasure", t.names())
        self.assertIn("@Dinosaur", t.names())

    def test_invasion_entry_reveals_dragons(self):
        t = self.t
        t.hand = ["Goldspan Dragon", "Ancient Copper Dragon"]
        before = sum(t.players[i].life for i in t.live() if i)
        p = self.enter("Invasion of Tarkir")
        after = sum(t.players[i].life for i in t.live() if i)
        self.assertEqual(p.defense, 5)
        self.assertEqual(before - after, 4)

    def test_ganax_visitor_mandatory_loop_is_detected(self):
        self.enter("Draconic Visitor")
        self.enter("Ganax, Astral Hunter")
        self.assertEqual(self.t.winner, -1)
        self.assertEqual(self.t.reason, "mandatory_loop")

    def test_ganax_visitor_with_damage_can_win(self):
        self.enter("Dragon Tempest")
        self.enter("Draconic Visitor")
        self.enter("Ganax, Astral Hunter")
        self.assertEqual(self.t.winner, 0)

    def test_siege_continuous_bonus_on_later_creature(self):
        t = self.t
        siege = self.enter("Frostcliff Siege")
        dragon = self.enter("Goldspan Dragon")
        self.assertEqual(dragon.power, dragon.base_power + 1)
        self.assertIn("trample", dragon.traits)
        t.remove(siege, "destroy", "test", 1)
        self.assertEqual(dragon.power, dragon.base_power)

    def test_spawn_is_mana_without_haste(self):
        t = self.t
        self.enter("Kozilek's Unsealing")
        spawn = t.add(0, "unit", 0, 1, token=True)
        t.labels[spawn.uid] = "@Spawn"
        self.assertTrue(t.pay_symbols(("1",)))
        self.assertIsNone(t.owner(spawn))

    def test_goldspan_treasures_produce_two(self):
        t = self.t
        self.enter("Goldspan Dragon")
        t.make_treasure()
        self.assertTrue(t.pay_symbols(("R", "R")))

    def test_mistrise_cannot_spend_treasure_on_failed_protection(self):
        t = self.t
        t.play_land("Mistrise Village")
        t.make_treasure()
        t.hand = ["Ancient Copper Dragon"]
        before = t.names().count("@Treasure")
        self.assertFalse(t.cast_card("Ancient Copper Dragon"))
        self.assertEqual(t.names().count("@Treasure"), before)
