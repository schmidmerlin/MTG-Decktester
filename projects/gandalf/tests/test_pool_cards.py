import unittest
from projects.gandalf.run_pool import PoolPilot
from projects.gandalf.rules import GANDALF


def fixture():
    t = PoolPilot(seed=24)
    t.initialize_effects()
    t.library = ["Island"] * 20 + ["Stock Up", "Frantic Search", "Arcane Signet"]
    t.fixture_library = t.library
    t.playable_exile = []
    t.command, t.command_casts, t.land_dropped = True, 0, False
    t.phase = "main"
    t.players[0].turns = 3
    t.mana_pool = list("WURC" * 20)
    return t


def cast(t, name):
    t.hand.append(name)
    assert t.cast_from_hand(name, free=True)
    t.resolve_gandalf_triggers()


class PoolCardPaths(unittest.TestCase):
    def test_enlightened_tutor_top_not_hand(self):
        t = fixture()
        cast(t, "Enlightened Tutor")
        self.assertEqual(t.library[-1], "Arcane Signet")
        self.assertNotIn("Arcane Signet", t.hand)

    def test_gamble_discards_at_random_after_search(self):
        t = fixture()
        t.hand = ["Plains"]
        cast(t, "Gamble")
        self.assertEqual(len(t.hand), 1)
        self.assertEqual(len(t.graveyard), 2)

    def test_intuition_and_gifts_split_distinct_names(self):
        for name, hand, grave in (("Intuition", 1, 3), ("Gifts Ungiven", 2, 3)):
            t = fixture()
            t.library.append("Plains")
            cast(t, name)
            self.assertEqual(len(t.hand), hand)
            self.assertEqual(len(t.graveyard), grave)

    def test_helping_hand_tapped_and_illegal_target(self):
        t = fixture()
        t.graveyard = ["Balmor, Battlemage Captain"]
        cast(t, "Helping Hand")
        self.assertTrue(next(p for p in t.units(0) if t.permanent_name(p) == "Balmor, Battlemage Captain").tapped)
        self.assertIsNone(t.plan_spell("Helping Hand"))

    def test_storm_of_souls_returns_spirits_and_exiles(self):
        t = fixture()
        t.graveyard = ["Balmor, Battlemage Captain"]
        cast(t, "Storm of Souls")
        p = t.units(0)[0]
        self.assertEqual((p.power, p.tough), (1, 1))
        self.assertIn("flying", p.traits)
        self.assertTrue(t.has_type(p, "Spirit"))
        self.assertIn("Storm of Souls", t.exile)
        self.assertNotIn("Storm of Souls", t.graveyard)

    def test_timetwister_shuffles_before_drawing(self):
        t = fixture()
        t.hand, t.graveyard = ["Plains"], ["Mountain"]
        cast(t, "Timetwister")
        self.assertEqual(len(t.hand), 7)
        self.assertEqual(t.graveyard, ["Timetwister"])

    def test_dragonstorm_puts_dragon_without_cast(self):
        t = fixture()
        t.library.append("Niv-Mizzet, the Firemind")
        cast(t, "Dragonstorm")
        self.assertTrue(any(t.permanent_name(p) == "Niv-Mizzet, the Firemind" for p in t.units(0)))
        self.assertNotIn("Niv-Mizzet, the Firemind", t.cast_log)

    def test_circuit_copies_next_spell_once(self):
        t = fixture()
        t.hand = ["Brainstorm"]
        cast(t, "Complete the Circuit")
        self.assertTrue(t.pool_circuit)
        cast(t, "Brainstorm")
        self.assertFalse(t.pool_circuit)
        self.assertEqual(sum(e["event"] == "copy_spell" for e in t.log), 2)

    def test_brain_freeze_mills_without_immediate_loss(self):
        t = fixture()
        cast(t, "Brain Freeze")
        self.assertEqual(t.opponent_library[1], 87)
        self.assertIsNone(t.winner)

    def test_fierce_requires_commander_for_free(self):
        t = fixture()
        t.hand, t.mana_pool = ["Fierce Guardianship"], []
        self.assertFalse(t.answer(0, "counter", "spell"))
        t.put(GANDALF, commander=True)
        self.assertFalse(t.answer(0, "counter", "unit"))
        self.assertTrue(t.answer(0, "counter", "spell"))
        self.assertIn("Fierce Guardianship", t.graveyard)

    def test_force_pitches_other_blue_card(self):
        t = fixture()
        t.hand, t.mana_pool = ["Force of Will", "Brainstorm"], []
        life = t.players[0].life
        self.assertTrue(t.answer(0, "counter", "spell"))
        self.assertEqual(t.players[0].life, life-1)
        self.assertIn("Brainstorm", t.exile)
        self.assertIn("Force of Will", t.graveyard)

    def test_lotus_petal_sacrificed_only_when_used(self):
        t = fixture()
        t.hand = ["Lotus Petal"]
        self.assertTrue(t.cast_permanent("Lotus Petal"))
        t.resolve_gandalf_triggers()
        t.mana_pool.clear()
        self.assertTrue(t.can_pay("{U}"))
        self.assertTrue(t.pay_cost("{U}"))
        self.assertIn("Lotus Petal", t.graveyard)
        self.assertFalse(t.can_pay("{U}"))

    def test_firemind_draw_triggers_damage(self):
        t = fixture()
        t.put("Niv-Mizzet, the Firemind")
        life = t.players[1].life
        t.draw("test")
        t.resolve_gandalf_triggers()
        self.assertEqual(t.players[1].life, life-1)

    def test_curiosity_attaches_and_draws_on_damage(self):
        t = fixture()
        p = t.put("Balmor, Battlemage Captain")
        t.hand = ["Curiosity"]
        self.assertTrue(t.cast_permanent("Curiosity"))
        t.resolve_gandalf_triggers()
        aura = next(q for q in t.pieces(0) if t.permanent_name(q) == "Curiosity")
        self.assertEqual(aura.attached_to, p.uid)
        before = len(t.hand)
        t.pool_damage_triggers(p.uid, 1, 2, noncombat=False)
        t.resolve_gandalf_triggers()
        self.assertEqual(len(t.hand), before+1)
        t.remove(p, "exile", "test", 1)
        self.assertIn("Curiosity", t.graveyard)

    def test_visionary_only_noncombat(self):
        t = fixture()
        t.put("Niv-Mizzet, Visionary")
        before = len(t.hand)
        t.pool_damage_triggers(None, 1, 2, noncombat=False)
        t.resolve_gandalf_triggers()
        self.assertEqual(len(t.hand), before)
        t.damage_opponent(2, "test")
        t.resolve_gandalf_triggers()
        self.assertEqual(len(t.hand), before+2)

    def test_storm_copies_do_not_count_as_casts(self):
        t = fixture()
        t.cast_this_turn = ["Island", "Stock Up"]
        cast(t, "Brain Freeze")
        self.assertEqual(t.opponent_library[1], 81)
        self.assertEqual(sum(e["event"] == "copy_spell" for e in t.log), 2)
        self.assertEqual(t.cast_this_turn, ["Island", "Stock Up", "Brain Freeze"])

    def test_circuit_convoke_taps_creature(self):
        t = fixture()
        p = t.put("Balmor, Battlemage Captain")
        t.mana_pool = list("UCCCC")
        t.hand = ["Complete the Circuit", "Brainstorm"]
        self.assertTrue(t.cast_from_hand("Complete the Circuit"))
        t.resolve_gandalf_triggers()
        self.assertTrue(p.tapped)

    def test_narset_loyalty_and_selection(self):
        t = fixture()
        t.hand = ["Narset, Parter of Veils"]
        self.assertTrue(t.cast_permanent("Narset, Parter of Veils"))
        t.resolve_gandalf_triggers()
        p = next(q for q in t.pieces(0) if t.permanent_name(q) == "Narset, Parter of Veils")
        self.assertEqual(p.loyalty, 5)
        self.assertTrue(t.activate_pool_narset(p))
        t.resolve_gandalf_triggers()
        self.assertEqual(p.loyalty, 3)
        self.assertFalse(t.activate_pool_narset(p))
        self.assertTrue(t.hand)

    def test_breach_escapes_and_sacrifices(self):
        t = fixture()
        t.put("Underworld Breach")
        t.graveyard = ["Stock Up", "Island", "Plains", "Mountain"]
        t.play_main(land=False)
        self.assertIn("Island", t.exile)
        self.assertTrue(any(e["event"] == "escape" and e["card"] == "Stock Up" for e in t.log))
        t.cleanup_effects()
        self.assertIn("Underworld Breach", t.graveyard)

    def test_dream_halls_requires_shared_color_and_preserves_tax(self):
        t = fixture()
        t.put("Dream Halls")
        t.hand, t.mana_pool = ["Brainstorm", "Plains"], []
        self.assertFalse(t.can_pay("{U}", card="Brainstorm"))
        t.hand.append("Frantic Search")
        self.assertTrue(t.can_pay("{U}", card="Brainstorm"))
        self.assertFalse(t.can_pay("{U}", card="Brainstorm", tax=2))
        self.assertTrue(t.pay_cost("{U}", card="Brainstorm"))
        self.assertIn("Frantic Search", t.graveyard)
        self.assertIn("Brainstorm", t.hand)

    def test_wheel_misfortune_lowest_does_not_draw(self):
        t = fixture()
        for i in range(1, 4):
            t.players[i].stock = 7
        t.hand = ["Wheel of Misfortune"]
        life = t.players[0].life
        self.assertTrue(t.cast_from_hand("Wheel of Misfortune", free=True))
        t.resolve_gandalf_triggers()
        self.assertEqual(t.players[0].life, life-7)
        self.assertEqual(t.hand, [])

    def test_firemind_tap_requires_ready(self):
        t = fixture()
        p = t.put("Niv-Mizzet, the Firemind")
        before = len(t.hand)
        t.use_utility()
        self.assertFalse(p.tapped)
        t.players[0].turns += 1
        t.use_utility()
        self.assertTrue(p.tapped)
        self.assertEqual(len(t.hand), before+1)
