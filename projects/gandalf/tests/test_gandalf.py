import unittest
from projects.gandalf.diagnostic import DiagnosticTable
from projects.gandalf.rules import GANDALF, free_cost


class GandalfTests(unittest.TestCase):
    def setUp(self):
        self.t = DiagnosticTable()
        self.t.fixture_library = ["Island"] * 30

    def test_count_is_rechecked_on_resolution(self):
        t = self.t
        g = t.put(GANDALF)
        t.put("Balmor, Battlemage Captain")
        t.hand = ["Frantic Search"]
        t.queue_gandalf_combat(0)
        t.remove(g, "exile", "test", 1)
        t.resolve_gandalf_triggers()
        self.assertEqual([e["limit"] for e in t.log if e["event"] == "gandalf_resolve"], [2])
        self.assertFalse(t.cast_log)

    def test_added_wizard_before_resolution_increases_limit(self):
        t = self.t
        t.put(GANDALF)
        t.hand = ["Frantic Search"]
        t.queue_gandalf_combat(0)
        t.put("Balmor, Battlemage Captain")
        t.resolve_gandalf_triggers()
        self.assertEqual(t.cast_log, ["Frantic Search"])

    def test_no_trigger_on_opponents_combat(self):
        self.t.put(GANDALF)
        self.t.before_combat(1)
        self.assertFalse(self.t.pending_gandalf)

    def test_harmonic_and_throne_add_triggers(self):
        t = self.t
        t.put(GANDALF)
        t.put("Harmonic Prodigy")
        t.put("Roaming Throne", chosen_type="Wizard")
        t.queue_gandalf_combat(0)
        self.assertEqual(len(t.pending_gandalf), 3)

    def test_throne_wrong_type_does_not_double(self):
        t = self.t
        t.put(GANDALF)
        t.put("Roaming Throne", chosen_type="Human")
        t.queue_gandalf_combat(0)
        self.assertEqual(len(t.pending_gandalf), 1)

    def test_veyran_does_not_double_combat_trigger(self):
        t = self.t
        t.put(GANDALF)
        t.put("Veyran, Voice of Duality")
        t.queue_gandalf_combat(0)
        self.assertEqual(len(t.pending_gandalf), 1)

    def test_free_cast_draw_discard_and_treasure(self):
        t = self.t
        t.put(GANDALF)
        t.put("Balmor, Battlemage Captain")
        t.hand = ["Big Score", "Island"]
        t.before_combat(0)
        self.assertEqual(t.cast_log, ["Big Score"])
        self.assertIn("Island", t.graveyard)
        self.assertIn("Big Score", t.graveyard)
        self.assertEqual(len(t.hand), 2)
        self.assertEqual(len(t.pieces(0, "mana_rock")), 2)

    def test_mandatory_discard_cannot_be_waived(self):
        t = self.t
        t.put(GANDALF)
        t.put("Balmor, Battlemage Captain")
        t.hand = ["Big Score"]
        t.before_combat(0)
        self.assertFalse(t.cast_log)
        self.assertEqual(t.hand, ["Big Score"])

    def test_free_cost_rejects_x_and_alternative(self):
        d = self.t.data["Mizzix's Mastery"]
        self.assertEqual(free_cost(d, additional=("discard",)), ("discard",))
        with self.assertRaises(ValueError):
            free_cost(d, x=1)
        with self.assertRaises(ValueError):
            free_cost(d, alternative=True)

    def test_counter_not_cast_without_spell(self):
        self.t.put(GANDALF)
        self.t.hand = ["Arcane Denial"]
        self.t.before_combat(0)
        self.assertFalse(self.t.cast_log)

    def test_counter_target_restriction(self):
        self.assertIsNone(self.t.free_plan("Swan Song", stack_spell={"types": ["Creature"]}))
        self.assertIsNotNone(self.t.free_plan("Swan Song", stack_spell={"types": ["Instant"]}))

    def test_flame_modes_depend_on_wizard_at_cast(self):
        t = self.t
        self.assertEqual(t.flame_plan("Flame of Anor").modes, ("draw",))
        t.put(GANDALF)
        self.assertEqual(t.flame_plan("Flame of Anor").modes, ("draw",))

    def test_nonlegendary_wizard_does_not_raise_limit(self):
        t = self.t
        t.put(GANDALF)
        t.put("Archmage Emeritus")
        self.assertEqual(t.wizard_count(legendary=True), 1)
        self.assertEqual(t.wizard_count(), 2)

    def test_cast_triggers_resolve_before_spell(self):
        t = self.t
        t.put(GANDALF)
        t.put("Balmor, Battlemage Captain")
        t.put("Archmage Emeritus")
        t.hand = ["Frantic Search"]
        t.before_combat(0)
        draws = [e for e in t.log if e["event"] == "access"]
        self.assertEqual(draws[0]["source"], "Archmage Emeritus")
        self.assertEqual(draws[1]["source"], "Frantic Search")



class AdditionalTests(unittest.TestCase):
    def setUp(self):
        self.t = DiagnosticTable()
        self.t.fixture_library = ["Island"] * 30

    def test_gogo_copies_ability_without_casting_it(self):
        t = self.t
        t.players[0].turns = 2
        t.put(GANDALF)
        gogo = t.put("Gogo, Master of Mimicry")
        gogo.entered = 1
        t.hand = ["Distant Melody", "Distant Melody"]
        t.mana_pool = list("CCCC")
        t.queue_gandalf_combat(0)
        self.assertTrue(t.activate_gogo(gogo, t.pending_gandalf[0], 2))
        t.resolve_gandalf_triggers()
        self.assertEqual(t.cast_log, ["Distant Melody", "Distant Melody"])
        self.assertTrue(gogo.tapped)
        self.assertFalse(t.mana_pool)

    def test_gogo_cannot_copy_its_own_ability(self):
        t = self.t
        t.players[0].turns = 2
        g = t.put("Gogo, Master of Mimicry")
        g.entered = 1
        t.put(GANDALF)
        t.mana_pool = list("CCCC")
        t.queue_gandalf_combat(0)
        self.assertTrue(t.activate_gogo(g, t.pending_gandalf[0], 1))
        self.assertFalse(t.activate_gogo(g, t.pending_gandalf[-1], 1))

    def test_gogo_requires_real_mana_and_untapped_source(self):
        t = self.t
        g = t.put("Gogo, Master of Mimicry")
        t.put(GANDALF)
        t.queue_gandalf_combat(0)
        self.assertFalse(t.activate_gogo(g, t.pending_gandalf[0], 1))
        t.players[0].turns = 2
        self.assertFalse(t.activate_gogo(g, t.pending_gandalf[0], 1))
        self.assertFalse(g.tapped)

    def test_flame_two_modes_with_wizard_and_target(self):
        t = self.t
        t.put(GANDALF)
        t.put("Balmor, Battlemage Captain")
        enemy = t.add(1, "unit", 3, 3)
        t.hand = ["Flame of Anor"]
        plan = t.free_plan("Flame of Anor")
        self.assertEqual(set(plan.modes), {"draw", "damage"})
        t.before_combat(0)
        self.assertIsNone(t.owner(enemy))
        self.assertEqual(len(t.hand), 2)

    def test_flame_one_mode_without_wizard(self):
        t = self.t
        t.add(1, "unit", 3, 3)
        self.assertEqual(len(t.free_plan("Flame of Anor").modes), 1)

    def test_wizard_count_for_distant_melody(self):
        t = self.t
        t.put(GANDALF)
        t.put("Archmage Emeritus")
        t.put("Balmor, Battlemage Captain")
        t.hand = ["Distant Melody"]
        t.before_combat(0)
        self.assertEqual(len(t.hand), 4)

    def test_legendary_sorcery_requires_legendary_creature(self):
        t = self.t
        self.assertIsNone(t.free_plan("Urza's Ruinous Blast"))
        t.put(GANDALF)
        self.assertIsNotNone(t.free_plan("Urza's Ruinous Blast"))

class ManaTests(unittest.TestCase):
    def setUp(self):
        self.t = DiagnosticTable()
        self.t.fixture_library = ["Island"] * 30

    def test_fetch_replaces_land_and_pays_life(self):
        t = self.t
        t.fixture_library = ["Plains", "Island"]
        self.assertTrue(t.play_land_face("Arid Mesa"))
        self.assertEqual(t.players[0].life, 39)
        self.assertEqual(len(t.own_lands()), 1)
        self.assertEqual(t.land_name(t.own_lands()[0]), "Plains")

    def test_shock_entry_and_checkland(self):
        t = self.t
        t.play_land_face("Hallowed Fountain", pay_life=True)
        self.assertEqual(t.players[0].life, 38)
        t.play_land_face("Island")
        t.play_land_face("Deserted Beach")
        self.assertFalse(t.own_lands()[-1].tapped)

    def test_cavern_restriction_and_single_use(self):
        t = self.t
        t.play_land_face("Cavern of Souls", chosen_type="Wizard")
        self.assertFalse(t.pay_cost("{U}", card="Frantic Search"))
        self.assertTrue(t.pay_cost("{U}", card=GANDALF))
        self.assertTrue(t.own_lands()[0].tapped)
        self.assertFalse(t.pay_cost("{C}", card=GANDALF))

    def test_plaza_restricts_any_color_to_legendary(self):
        t = self.t
        t.play_land_face("Plaza of Heroes")
        self.assertFalse(t.pay_cost("{U}", card="Frantic Search"))
        self.assertTrue(t.pay_cost("{U}", card=GANDALF))

    def test_signet_needs_activation_mana(self):
        t = self.t
        signet = t.put("Izzet Signet")
        self.assertFalse(t.activate_izzet_signet(signet))
        self.assertFalse(signet.tapped)
        t.play_land_face("Island")
        self.assertTrue(t.activate_izzet_signet(signet))
        self.assertTrue(t.pay_cost("{U}{R}", card=GANDALF))

    def test_tree_city_counts_chosen_creatures(self):
        t = self.t
        t.play_land_face("Three Tree City", chosen_type="Wizard")
        t.play_land_face("Island")
        t.play_land_face("Mountain")
        t.put(GANDALF)
        t.put("Balmor, Battlemage Captain")
        self.assertTrue(t.activate_tree_city(t.own_lands()[0], "U"))
        self.assertEqual(t.mana_pool, ["U", "U"])

    def test_free_cast_cost_does_not_erase_additional_generic(self):
        from projects.gandalf.mana import casting_cost
        self.assertEqual(casting_cost("{X}{R}", free=True, tax=2)[0], ("2",))
        self.assertEqual(casting_cost("{X}{R}", x=3, reduction=1)[0], ("2", "R"))

    def test_vivi_once_per_turn(self):
        t = self.t
        v = t.put("Vivi Ornitier")
        v.power = 3
        self.assertTrue(t.activate_vivi(v, "URR"))
        self.assertFalse(t.activate_vivi(v, "URR"))
        self.assertEqual(t.mana_pool, list("URR"))

class SynergyTests(unittest.TestCase):
    def setUp(self):
        self.t = DiagnosticTable()
        self.t.fixture_library = ["Island"] * 50

    def test_chosen_type_on_land_does_not_make_wizard(self):
        t = self.t
        t.play_land_face("Cavern of Souls", chosen_type="Wizard")
        self.assertEqual(t.wizard_count(), 0)

    def test_hall_copy_counts_as_legendary_wizard(self):
        t = self.t
        t.put(GANDALF)
        hall = t.put("Hall of Echoes")
        for _ in range(5):
            t.put("Island")
        self.assertTrue(t.activate_hall(hall, t.units(0)[0]))
        self.assertEqual(t.wizard_count(legendary=True), 2)
        t.end_copy_effects()
        self.assertEqual(t.wizard_count(legendary=True), 1)
        self.assertEqual(hall.kind, "land")

    def test_kaza_counts_wizards_on_activation(self):
        t = self.t
        t.players[0].turns = 2
        t.put(GANDALF)
        kaza = t.put("Kaza, Roil Chaser")
        self.assertTrue(t.activate_kaza(kaza))
        t.put("Archmage Emeritus")
        self.assertEqual(t.spell_reduction("Frantic Search"), 2)
        self.assertFalse(t.activate_kaza(kaza))

    def test_cost_reducers_apply_to_generic_only(self):
        from projects.gandalf.mana import casting_cost
        t = self.t
        t.put("Archmage of Runes")
        t.put("Ral, Monsoon Mage")
        self.assertEqual(t.spell_reduction("Frantic Search"), 2)
        self.assertEqual(casting_cost("{2}{U}", reduction=2)[0], ("U",))

    def test_veyran_and_harmonic_stack_additively(self):
        t = self.t
        p = t.put("Archmage Emeritus")
        t.put("Harmonic Prodigy")
        t.put("Veyran, Voice of Duality")
        self.assertEqual(t.trigger_copies(p, cast_event=True), 3)

    def test_urza_preserves_legendary_and_lands(self):
        t = self.t
        t.put(GANDALF)
        t.put("Balmor, Battlemage Captain")
        t.put("Jori En, Ruin Diver")
        ordinary = t.put("Archmage Emeritus")
        t.play_land_face("Island")
        t.hand = ["Urza's Ruinous Blast"]
        t.before_combat(0)
        self.assertIsNone(t.owner(ordinary))
        self.assertEqual(t.wizard_count(legendary=True), 3)
        self.assertEqual(len(t.own_lands()), 1)

class CastingTests(unittest.TestCase):
    def setUp(self):
        self.t = DiagnosticTable()
        self.t.fixture_library = ["Island"] * 30

    def test_paid_cast_requires_mana_and_discard(self):
        t = self.t
        t.phase = "main"
        t.hand = ["Big Score", "Island"]
        self.assertFalse(t.cast_from_hand("Big Score"))
        self.assertEqual(t.hand, ["Big Score", "Island"])
        t.mana_pool = list("RRCC")
        self.assertTrue(t.cast_from_hand("Big Score"))
        t.resolve_gandalf_triggers()
        self.assertIn("Island", t.graveyard)
        self.assertFalse(t.mana_pool)

    def test_sorcery_cannot_be_normally_cast_in_combat(self):
        t = self.t
        t.phase = "combat"
        t.hand = ["Distant Melody"]
        t.mana_pool = list("UUUC")
        self.assertFalse(t.cast_from_hand("Distant Melody"))
        self.assertEqual(t.mana_pool, list("UUUC"))

    def test_free_cast_with_generic_reduction_does_not_create_mana(self):
        t = self.t
        t.put("Archmage of Runes")
        t.put(GANDALF)
        t.put("Balmor, Battlemage Captain")
        t.hand = ["Frantic Search"]
        t.before_combat(0)
        self.assertEqual(t.cast_log, ["Frantic Search"])
        self.assertFalse(t.mana_pool)

class CopyTests(unittest.TestCase):
    def setUp(self):
        self.t = DiagnosticTable()
        self.t.fixture_library = ["Island"] * 50

    def test_copy_triggers_magecraft_without_casting_again(self):
        t = self.t
        t.put(GANDALF)
        t.put("Balmor, Battlemage Captain")
        t.put("Double Vision")
        t.put("Archmage Emeritus")
        t.hand = ["Frantic Search"]
        t.before_combat(0)
        self.assertEqual(t.cast_log, ["Frantic Search"])
        self.assertEqual(sum(e["event"] == "copy_spell" for e in t.log), 1)
        self.assertEqual(sum(e["event"] == "access" and e["source"] == "Archmage Emeritus"
                             for e in t.log), 2)
        self.assertEqual(t.graveyard.count("Frantic Search"), 1)

    def test_double_vision_only_first_spell(self):
        t = self.t
        t.put(GANDALF)
        t.put("Balmor, Battlemage Captain")
        t.put("Double Vision")
        t.hand = ["Frantic Search"]
        t.before_combat(0)
        t.hand = ["Frantic Search"]
        t.before_combat(0)
        self.assertEqual(sum(e["event"] == "copy_spell" for e in t.log), 1)

    def test_thousand_year_storm_copies_for_previous_spells(self):
        t = self.t
        t.put(GANDALF)
        t.put("Balmor, Battlemage Captain")
        t.put("Thousand-Year Storm")
        t.cast_this_turn = ["Frantic Search", "Frantic Search"]
        t.hand = ["Frantic Search"]
        t.before_combat(0)
        self.assertEqual(sum(e["event"] == "copy_spell" for e in t.log), 2)

if __name__ == "__main__":
    unittest.main()
