import unittest
from projects.sarkhan.pilot import SarkhanPilot


class ReviewPaths(unittest.TestCase):
    def setUp(self):
        self.t = SarkhanPilot(seed=82)
        self.t.load_deck(["Island"] * 50 + ["Mountain"] * 49)
        self.t.hand = []

    def enter(self, name):
        p = self.t.put(name, chosen_type="Dragon")
        self.t.permanent_effects(p, name)
        return p

    def test_shadowspear_equip_pays_once_and_grants_toughness(self):
        d = self.enter("Goldspan Dragon")
        spear = self.enter("Shadowspear")
        before = (d.power, d.tough)
        self.t.play_land("Mountain")
        self.t.play_land("Island")
        self.t.phase = "main"
        self.t.equip_shadowspear()
        self.assertEqual(spear.attached_to, d.uid)
        self.assertEqual((d.power, d.tough), (before[0]+1, before[1]+1))
        self.assertEqual(sum(p.tapped for p in self.t.pieces(0) if p.kind == "land"), 2)

    def test_shadowspear_suppression_and_cleanup(self):
        self.enter("Shadowspear")
        enemy = self.t.add(1, "unit", 3, 3, traits=("hexproof", "indestructible"))
        self.t.play_land("Mountain")
        self.assertFalse(self.t.legal(enemy, "destroy", 0))
        self.assertTrue(self.t.activate_shadowspear([enemy]))
        self.assertTrue(self.t.legal(enemy, "destroy", 0))
        self.t.own_turn()
        self.assertFalse(self.t.legal(enemy, "destroy", 0))

    def test_mana_rocks_and_reducers(self):
        for name in ["Arcane Signet", "Sol Ring", "Talisman of Creativity",
                     "Fellwar Stone", "Carnelian Orb of Dragonkind"]:
            with self.subTest(card=name):
                t = SarkhanPilot(seed=1)
                t.put(name)
                self.assertTrue(t.sources())
        for name in ["Dragonlord's Servant", "Dragonspeaker Shaman",
                     "Ruby Medallion", "Herald's Horn", "Urza's Incubator", "The Fire Crystal"]:
            with self.subTest(card=name):
                t = SarkhanPilot(seed=1)
                t.put(name, chosen_type="Dragon")
                self.assertGreater(t.cost_reduction("Goldspan Dragon"), 0)

    def test_combat_damage_rewards_use_actual_recipient(self):
        for name in ["Goldlust Triad", "Cavern-Hoard Dragon", "Hellkite Tyrant"]:
            with self.subTest(card=name):
                t = SarkhanPilot(seed=2)
                p = t.put(name)
                artifact = t.add(1, "mana_rock")
                artifact.card_types = {"artifact"}
                t.after_damage_step(0, [(p, 1, 3)], 1, None)
                if name == "Hellkite Tyrant":
                    self.assertEqual(t.owner(artifact), 0)
                else:
                    self.assertIn("@Treasure", t.names())

    def test_parapet_modes_not_repeated(self):
        self.enter("Parapet Thrasher")
        d = self.enter("Goldspan Dragon")
        self.t.library = ["Island"] * 10
        self.t.after_damage_step(0, [(d, 1, 2)], 1, None)
        self.t.after_damage_step(0, [(d, 2, 2)], 1, None)
        self.assertEqual(self.t.parapet_used, {"exile", "damage"})

    def test_terror_of_mount_velus_grants_double_strike(self):
        d = self.enter("Goldspan Dragon")
        self.enter("Terror of Mount Velus")
        self.assertIn("double", d.traits)

    def test_terror_of_the_peaks_entry_damage(self):
        self.enter("Terror of the Peaks")
        before = sum(p.life for p in self.t.players[1:])
        self.enter("Goldspan Dragon")
        self.assertEqual(before - sum(p.life for p in self.t.players[1:]), 4)

    def test_fire_crystal_grants_haste_to_later_creatures(self):
        self.enter("The Fire Crystal")
        d = self.enter("Goldspan Dragon")
        self.assertIn("haste", d.traits)
        self.assertEqual(self.t.cost_reduction("Goldspan Dragon"), 1)

    def test_smaug_attack_trigger_does_not_require_player_damage(self):
        d = self.enter("Smaug the Magnificent")
        self.t.make_treasure()
        before = sum(p.life for p in self.t.players[1:])
        self.t.after_attackers(0, [(d, 1)])
        self.assertEqual(before - sum(p.life for p in self.t.players[1:]), 1)

    def test_bonehoard_upkeep_both_card_types(self):
        self.enter("Bonehoard Dracosaur")
        self.t.library = ["Mountain", "Goldspan Dragon"]
        self.t.upkeep_cards()
        self.assertIn("@Treasure", self.t.names())
        self.assertIn("@Dinosaur", self.t.names())
        self.assertIn("Mountain", self.t.exiled_play)
        self.assertIn("Goldspan Dragon", self.t.exiled_play)

    def test_sarkhan_keeps_stronger_copy(self):
        commander = self.enter("Sarkhan, Soul Aflame")
        strong = self.enter("Ancient Copper Dragon")
        weak = self.enter("Dragonlord's Servant")
        self.assertEqual(self.t.dragon_name(commander), "Ancient Copper Dragon")
        self.assertEqual(commander.power, strong.power)
        self.assertNotEqual(self.t.dragon_name(commander), self.t.dragon_name(weak))

    def test_astral_dragon_copies_own_noncreature(self):
        self.enter("Dragon Tempest")
        self.enter("Astral Dragon")
        copies = [p for p in self.t.units(0) if self.t.labels.get(p.uid) == "Dragon Tempest"]
        self.assertEqual(len(copies), 2)
        self.assertTrue(all((p.power, p.tough) == (3, 3) and self.t.is_dragon(p) for p in copies))

    def test_swat_redirects_to_legal_alternative(self):
        original = self.enter("Goldspan Dragon")
        other = self.t.add(1, "unit", 2, 2)
        other.card_types = {"creature"}
        self.t.put("Sarkhan, Soul Aflame", commander=True)
        self.t.hand = ["Deflecting Swat"]
        self.t.sync_responses()
        self.assertFalse(self.t.targeted(1, original, "exile"))
        self.assertEqual(self.t.owner(original), 0)
        self.assertIsNone(self.t.owner(other))
        self.assertNotIn("Deflecting Swat", self.t.hand)

    def test_study_and_remora_use_observed_spell_categories(self):
        self.enter("Rhystic Study")
        self.enter("Mystic Remora")
        before = len(self.t.hand)
        self.t.spend(1, 0, "unit")
        self.assertEqual(len(self.t.hand), before + 1)
        self.t.spend(1, 0, "engine")
        self.assertEqual(len(self.t.hand), before + 3)

    def test_steel_uses_shared_values_for_all_damaged_players(self):
        steel = self.enter("Steel Hellkite")
        first = self.t.add(1, "unit", 3, 3)
        second = self.t.add(2, "unit", 3, 3)
        self.assertEqual((first.mana_value, second.mana_value), (2, 2))
        self.t.play_land("Mountain")
        self.t.play_land("Mountain")
        self.t.after_damage_step(0, [(steel, 1, 5), (steel, 2, 5)], 1, None)
        self.assertIsNone(self.t.owner(first))
        self.assertIsNone(self.t.owner(second))
        self.assertTrue(steel.hellkite_used)

    def test_strix_only_counters_legal_spell_categories(self):
        for kind in ("removal", "stax", "engine", "spell", "wipe", "fort"):
            with self.subTest(kind=kind):
                t = SarkhanPilot(seed=3)
                t.hand = ["Strix Serenade"]
                t.play_land("Island")
                self.assertFalse(t.answer(0, "counter", kind))
                self.assertIn("Strix Serenade", t.hand)
        t = SarkhanPilot(seed=3)
        t.hand = ["Strix Serenade"]
        t.play_land("Island")
        self.assertTrue(t.answer(0, "counter", "unit"))

    def test_rift_can_target_noncreature_permanents(self):
        t = self.t
        engine = t.add(1, "engine")
        self.assertFalse(t.rift_main_worthy())
        engine.priority = 6
        self.assertTrue(t.rift_main_worthy())
        self.assertTrue(t.resolve_target_spell("Cyclonic Rift"))
        self.assertIsNone(t.owner(engine))

    def test_cori_does_not_spend_before_main_spells(self):
        t = self.t
        t.play_land("Island")
        t.play_land("Cori Mountain Monastery")
        for _ in range(3):
            t.play_land("Mountain")
        cori = next(p for p in t.pieces(0) if t.labels.get(p.uid) == "Cori Mountain Monastery")
        t.library = ["Goldspan Dragon"]
        t.utility_actions()
        self.assertFalse(cori.tapped)
        self.assertTrue(t.activate_cori_after_main())
        self.assertTrue(cori.tapped)
        self.assertIn("Goldspan Dragon", t.exiled_play)

    def test_any_target_damage_can_remove_a_threat(self):
        enemy = self.t.add(1, "unit", 4, 3, commander=True)
        enemy.priority = 5
        before = self.t.players[1].life
        self.t.hand = ["Goldspan Dragon"]
        self.enter("Invasion of Tarkir")
        self.assertIsNone(self.t.owner(enemy))
        self.assertEqual(self.t.players[1].life, before)

    def test_any_target_damage_prefers_lethal_player(self):
        enemy = self.t.add(1, "unit", 4, 2, commander=True)
        enemy.priority = 5
        self.t.players[1].life = 2
        self.enter("Invasion of Tarkir")
        self.assertFalse(self.t.players[1].alive)
        self.assertEqual(self.t.owner(enemy), 1)
