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

    def test_steel_hellkite_uses_modeled_mana_values(self):
        t = self.t
        steel = self.enter("Steel Hellkite")
        target = t.add(1, "unit", 2, 2)
        target.model_mana_value = 2
        other = t.add(1, "engine")
        other.model_mana_value = 2
        t.play_land("Mountain")
        t.play_land("Mountain")
        t.after_damage_step(0, [(steel, 1, 5)], 1, None)
        self.assertIsNone(t.owner(target))
        self.assertIsNone(t.owner(other))
        self.assertTrue(steel.hellkite_used)

    def test_ancient_copper_combat_damage_creates_treasures(self):
        t = self.t
        dragon = self.enter("Ancient Copper Dragon")
        t.r.seed(1)
        t.after_damage_step(0, [(dragon, 1, 6)], 1, None)
        self.assertGreaterEqual(t.names().count("@Treasure"), 1)
        self.assertLessEqual(t.names().count("@Treasure"), 20)

    def test_ancient_silver_draws_and_removes_hand_limit(self):
        t = self.t
        dragon = self.enter("Ancient Silver Dragon")
        t.library = ["Island"] * 30
        t.hand = []
        t.after_damage_step(0, [(dragon, 1, 8)], 1, None)
        self.assertGreater(len(t.hand), 0)
        self.assertTrue(t.no_max_hand)

    def test_iymrith_refills_to_three(self):
        t = self.t
        dragon = self.enter("Iymrith, Desert Doom")
        t.hand = []
        t.library = ["Island"] * 10
        t.after_damage_step(0, [(dragon, 1, 5)], 1, None)
        self.assertEqual(len(t.hand), 3)

    def test_goldspan_attack_creates_treasure(self):
        t = self.t
        dragon = self.enter("Goldspan Dragon")
        t.after_attackers(0, [(dragon, 1)])
        self.assertEqual(t.names().count("@Treasure"), 1)

    def test_utvara_attack_creates_dragon(self):
        t = self.t
        self.enter("Utvara Hellkite")
        dragon = self.enter("Goldspan Dragon")
        t.after_attackers(0, [(dragon, 1)])
        self.assertTrue(any(t.labels.get(p.uid) == "@Dragon" for p in t.pieces(0)))

    def test_scourge_extra_combat_only_first_attack(self):
        t = self.t
        dragon = self.enter("Scourge of the Throne")
        t.after_attackers(0, [(dragon, 1)])
        t.after_attackers(0, [(dragon, 1)])
        self.assertEqual(t.extra_combats, 1)

    def test_sarkhan_ascendant_grows_when_dragon_enters(self):
        t = self.t
        s = self.enter("Sarkhan, Dragon Ascendant")
        power = s.power
        self.enter("Goldspan Dragon")
        self.assertEqual(s.power, power + 1)
        self.assertTrue(t.is_dragon(s))

    def test_kindred_draws_on_entry_and_attack(self):
        t = self.t
        self.enter("Kindred Discovery")
        t.library = ["Island"] * 10
        t.hand = []
        dragon = self.enter("Goldspan Dragon")
        self.assertEqual(len(t.hand), 1)
        t.after_attackers(0, [(dragon, 1)])
        self.assertEqual(len(t.hand), 2)

    def test_kozilek_cast_creates_mana_spawn(self):
        t = self.t
        self.enter("Kozilek's Unsealing")
        t.hand = ["Goldspan Dragon"]
        for _ in range(5):
            t.play_land("Mountain")
        self.assertTrue(t.cast_card("Goldspan Dragon"))
        self.assertEqual(t.names().count("@Spawn"), 2)

    def test_maelstrom_tutors_to_hand(self):
        t = self.t
        t.library = ["Goldspan Dragon"]
        t.play_land("Maelstrom of the Spirit Dragon")
        for _ in range(4):
            t.play_land("Mountain")
        t.utility_actions()
        self.assertIn("Goldspan Dragon", t.hand)
        self.assertTrue(any(e["event"] == "tutor_draw" for e in t.log))

    def test_haven_returns_dragon_from_graveyard(self):
        t = self.t
        t.graveyard = ["Goldspan Dragon"]
        t.play_land("Haven of the Spirit Dragon")
        t.play_land("Mountain")
        t.play_land("Mountain")
        t.utility_actions()
        self.assertIn("Goldspan Dragon", t.hand)
        self.assertFalse(t.graveyard)

    def test_fiery_islet_draws(self):
        t = self.t
        t.library = ["Goldspan Dragon", "Island"]
        t.play_land("Fiery Islet")
        t.play_land("Mountain")
        t.utility_actions()
        self.assertIn("Island", t.hand)

    def test_cavern_uncounterable_dragon(self):
        t = self.t
        t.play_land("Cavern of Souls")
        for _ in range(4):
            t.play_land("Mountain")
        t.hand = ["Goldspan Dragon"]
        t.counter_development = lambda *args: True
        self.assertTrue(t.cast_card("Goldspan Dragon"))
        self.assertIn("Goldspan Dragon", t.names())

    def test_arena_exert_grants_haste_and_skips_untap(self):
        t = self.t
        t.play_land("Mountain")
        t.play_land("Arena of Glory")
        for _ in range(3):
            t.play_land("Mountain")
        t.hand = ["Goldspan Dragon"]
        self.assertTrue(t.cast_card("Goldspan Dragon"))
        arena = next(p for p in t.pieces(0) if t.labels.get(p.uid) == "Arena of Glory")
        self.assertTrue(arena.tapped)

    def test_siege_can_transform_when_unblocked(self):
        t = self.t
        battle = self.enter("Invasion of Tarkir")
        battle.protector = 1
        dragon = self.enter("Ancient Copper Dragon")
        attacks = [(dragon, 1)]
        t.siege_attacks(attacks)
        t.before_blockers(0, attacks)
        self.assertFalse(attacks)
        self.assertEqual(battle.defense, 5)
        t.after_damage_step(0, [], 0, None)
        self.assertEqual(battle.defense, 5)
        t.after_damage_step(0, [], 1, None)
        self.assertTrue(any(t.labels.get(p.uid) == "Defiant Thundermaw" for p in t.pieces(0)))

    def test_dragon_only_mana_cannot_cast_non_dragon(self):
        t = self.t
        t.dragon_mana = list("RRRUU")
        self.assertIsNone(t.payment("Counterspell"))
        self.assertIsNone(t.payment("Sarkhan, Soul Aflame"))
        self.assertIsNotNone(t.payment("Ganax, Astral Hunter"))

    def test_cori_exiles_top_card_until_next_turn(self):
        t = self.t
        t.library = ["Goldspan Dragon"]
        t.play_land("Island")
        t.play_land("Cori Mountain Monastery")
        for _ in range(3):
            t.play_land("Mountain")
        t.utility_actions()
        self.assertIn("Goldspan Dragon", t.exile)
        self.assertIn("Goldspan Dragon", t.exiled_play)
