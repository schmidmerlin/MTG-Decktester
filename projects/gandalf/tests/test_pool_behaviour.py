import unittest
from projects.gandalf.tests.test_pool_cards import fixture, cast
from projects.gandalf.rules import GANDALF, spell_type
from projects.gandalf.mana import FETCH, TYPES
from projects.gandalf.spell_policy import Plan


class PoolBehaviour(unittest.TestCase):
    def test_fetch_land_targets(self):
        for name in ("Bloodstained Mire", "Marsh Flats", "Misty Rainforest", "Polluted Delta",
                     "Windswept Heath", "Wooded Foothills"):
            with self.subTest(card=name):
                t = fixture()
                t.library = ["Plains", "Island", "Mountain", "Tundra", "Plateau", "Volcanic Island"]
                t.fixture_library = t.library
                life = t.players[0].life
                self.assertTrue(t.play_land_face(name))
                actual = t.land_name(t.own_lands()[0])
                self.assertTrue(TYPES[actual] & FETCH[name])
                self.assertEqual(t.players[0].life, life-1)

    def test_duals_produce_expected_colors(self):
        for name, colors in (("Plateau", "RW"), ("Tundra", "WU"), ("Volcanic Island", "UR"),
                             ("Turbulent Shore", "WU")):
            with self.subTest(card=name):
                t = fixture()
                for i in range(1, 4):
                    t.players[i].lands = 3
                self.assertTrue(t.play_land_face(name))
                self.assertTrue(set(colors) <= set().union(*(set("".join(s.outputs)) for s in t.land_sources())))

    def test_shivan_reef_life_and_colorless(self):
        t = fixture()
        t.play_land_face("Shivan Reef")
        t.mana_pool.clear()
        life = t.players[0].life
        self.assertTrue(t.pay_cost("{U}"))
        self.assertEqual(t.players[0].life, life-1)
        t.own_lands()[0].tapped = False
        self.assertTrue(t.pay_cost("{C}"))
        self.assertEqual(t.players[0].life, life-1)

    def test_minamo_untaps_legend(self):
        t = fixture()
        t.play_land_face("Minamo, School at Water's Edge")
        p = t.put("Kwain, Itinerant Meddler")
        p.tapped = True
        t.use_utility()
        self.assertFalse(p.tapped)

    def test_brainstorm_draws_three_puts_two_back(self):
        t = fixture()
        cast(t, "Brainstorm")
        self.assertEqual(len(t.hand), 1)
        self.assertIn(t.library[-1], ("Stock Up", "Frantic Search", "Arcane Signet"))

    def test_windfall_draw_size(self):
        t = fixture()
        t.hand = ["Plains", "Island", "Mountain"]
        for i in range(1, 4):
            t.players[i].stock = 5
        cast(t, "Windfall")
        self.assertEqual(len(t.hand), 5)

    def test_extra_turn_spells(self):
        for name in ("Capture of Jingzhou", "Temporal Manipulation"):
            with self.subTest(card=name):
                t = fixture()
                cast(t, name)
                self.assertEqual(t.extra_turns, [0])

    def test_full_throttle_and_world_at_war(self):
        for name, count in (("Full Throttle", 2), ("World at War", 1)):
            with self.subTest(card=name):
                t = fixture()
                cast(t, name)
                self.assertEqual(t.extra_combats, count)

    def test_approach_second_from_hand_wins(self):
        t = fixture()
        t.put(GANDALF)
        t.hand = ["Approach of the Second Sun"]
        self.assertTrue(t.cast_from_hand("Approach of the Second Sun"))
        t.resolve_gandalf_triggers()
        self.assertIsNone(t.winner)
        t.hand.append("Approach of the Second Sun")
        self.assertTrue(t.cast_from_hand("Approach of the Second Sun"))
        t.resolve_gandalf_triggers()
        self.assertEqual(t.winner, 0)

    def test_boros_modes(self):
        t = fixture()
        p = t.put("Balmor, Battlemage Captain")
        t.resolve_spell("Boros Charm", Plan("Boros Charm", modes=("double",), targets=(p,)))
        self.assertIn("double", p.traits)
        t.resolve_spell("Boros Charm", Plan("Boros Charm", modes=("indestructible",)))
        self.assertIn("indestructible", p.traits)

    def test_insurrection_takes_and_returns_creatures(self):
        t = fixture()
        p = t.add(1, "unit", 4, 4)
        cast(t, "Insurrection")
        self.assertEqual(t.owner(p), 0)
        self.assertIn("haste", p.traits)
        t.cleanup_effects()
        self.assertEqual(t.owner(p), 1)

    def test_inspired_ultimatum(self):
        t = fixture()
        life, foe = t.players[0].life, t.players[1].life
        cast(t, "Inspired Ultimatum")
        self.assertEqual(t.players[0].life, life+5)
        self.assertEqual(t.players[1].life, foe-5)
        self.assertEqual(len(t.hand), 5)

    def test_mnemonic_deluge_copies(self):
        t = fixture()
        t.graveyard = ["Frantic Search"]
        cast(t, "Mnemonic Deluge")
        self.assertIn("Frantic Search", t.exile)
        self.assertEqual(sum(e["event"] == "cast" and e.get("card") == "Frantic Search" for e in t.log), 3)

    def test_whirlwind_draws_on_noncreature_cast(self):
        t = fixture()
        t.put("Whirlwind of Thought")
        cast(t, "Brainstorm")
        self.assertEqual(sum(e["event"] == "access" and e.get("source") == "Whirlwind of Thought" for e in t.log), 1)

    def test_kykar_and_hermes_create_flying_tokens(self):
        for name in ("Kykar, Wind's Fury", "Kykar, Zephyr Awakener", "Hermes, Overseer of Elpis"):
            with self.subTest(card=name):
                t = fixture()
                t.put(name)
                cast(t, "Brainstorm")
                self.assertTrue(any(p.token and "flying" in p.traits for p in t.pieces(0)))

    def test_talrand_cast_trigger(self):
        t = fixture()
        t.put("Talrand, Sky Summoner")
        cast(t, "Brainstorm")
        self.assertTrue(any(p.token and "flying" in p.traits for p in t.pieces(0)))

    def test_counters_reject_creature_where_required(self):
        for name in ("Dovin's Veto",):
            t = fixture()
            self.assertIsNone(t.plan_spell(name, {"types": ["Creature"]}))
            self.assertIsNotNone(t.plan_spell(name, {"types": ["Sorcery"]}))

    def test_counterspell_and_baral(self):
        t = fixture()
        t.put("Baral, Chief of Compliance")
        t.hand = ["Counterspell", "Plains"]
        self.assertTrue(t.answer(0, "counter", "spell"))
        self.assertTrue(any(e["event"] == "cast" and e.get("card") == "Counterspell" for e in t.log))
        self.assertTrue(any(e["event"] == "access" and e.get("source") == "loot" for e in t.log))

    def test_akroma_and_protection(self):
        t = fixture()
        p = t.put(GANDALF, commander=True)
        cast(t, "Akroma's Will")
        self.assertTrue({"flying", "double", "indestructible"} <= set(p.traits))
        cast(t, "Teferi's Protection")
        self.assertTrue(p.phased)

    def test_karn_bounces_and_grants_turn(self):
        t = fixture()
        t.put(GANDALF)
        p = t.add(1, "unit", 4, 4)
        cast(t, "Karn's Temporal Sundering")
        self.assertEqual(t.extra_turns, [0])
        self.assertIsNone(t.owner(p))

    def test_multiversal_copies_nonlegendary(self):
        t = fixture()
        t.put(GANDALF)
        cast(t, "Multiversal Incursion")
        copies = [p for p in t.units(0) if p.token]
        self.assertEqual(len(copies), 1)
        self.assertFalse(t.is_legendary_wizard(copies[0]))

    def test_recurring_insight_uses_largest_opponent_hand(self):
        t = fixture()
        for i, n in enumerate((2, 5, 3), 1):
            t.players[i].stock = n
        cast(t, "Recurring Insight")
        self.assertEqual(len(t.hand), 5)
        self.assertIn("Recurring Insight", t.rebound)

    def test_solve_and_step_through(self):
        t = fixture()
        cast(t, "Solve the Equation")
        self.assertTrue(any(e["event"] == "access" and e.get("source_kind") == "tutor" for e in t.log))
        a, b = t.add(1, "unit", 4, 4), t.add(2, "unit", 3, 3)
        cast(t, "Step Through")
        self.assertIsNone(t.owner(a))
        self.assertIsNone(t.owner(b))

    def test_taunt_prevents_blocking(self):
        t = fixture()
        cast(t, "Taunt from the Rampart")
        self.assertEqual(t.cant_block_until_turn, t.players[0].turns + 1)

    def test_cadric_copies_another_legend(self):
        t = fixture()
        t.put("Cadric, Soul Kindler")
        p = t.put("Balmor, Battlemage Captain")
        t.on_enter(p)
        t.resolve_gandalf_triggers()
        self.assertTrue(any(q.token and "haste" in q.traits for q in t.units(0)))

    def test_gandalf_secret_fire_suspends_only_opponent_turn(self):
        t = fixture()
        t.put("Gandalf of the Secret Fire")
        t.active, t.phase = 1, "main"
        t.hand = ["Brainstorm"]
        self.assertTrue(t.cast_from_hand("Brainstorm", free=True))
        t.resolve_gandalf_triggers()
        self.assertIn(["Brainstorm", 3], t.suspended)
        self.assertIn("Brainstorm", t.exile)

    def test_gandalf_grey_cannot_repeat_modes(self):
        t = fixture()
        p = t.put("Gandalf the Grey")
        life = t.players[1].life
        t.grey_mode(p, "Brainstorm", Plan("Brainstorm"))
        self.assertLess(t.players[1].life, life)

    def test_glen_persist_returns_with_minus_counter(self):
        t = fixture()
        p = t.put("Glen Elendra Archmage")
        self.assertFalse(t.activate_glen(p, {"types": ["Creature"]}))
        self.assertTrue(t.activate_glen(p, {"types": ["Instant"]}))
        t.resolve_gandalf_triggers()
        q = next(q for q in t.units(0) if t.permanent_name(q) == "Glen Elendra Archmage")
        self.assertEqual(q.minus_counters, 1)

    def test_krile_returns_matching_creature_once(self):
        t = fixture()
        t.put("Krile Baldesion")
        t.graveyard = ["Adeliz, the Cinder Wind"]
        cast(t, "Stock Up")
        self.assertIn("Adeliz, the Cinder Wind", t.hand)

    def test_naru_copies_spell_on_stack(self):
        t = fixture()
        t.hand = ["Brainstorm", "Naru Meha, Master Wizard"]
        self.assertTrue(t.cast_from_hand("Brainstorm"))
        self.assertTrue(t.cast_permanent("Naru Meha, Master Wizard"))
        t.resolve_gandalf_triggers()
        self.assertTrue(any(e["event"] == "copy_spell" and e.get("card") == "Brainstorm" for e in t.log))

    def test_alisaie_second_spell_discount(self):
        t = fixture()
        t.put("Alisaie Leveilleur")
        t.cast_this_turn = ["Brainstorm"]
        t.mana_pool, t.hand = ["U"], ["Stock Up"]
        self.assertTrue(t.cast_from_hand("Stock Up"))
        t.resolve_gandalf_triggers()
        self.assertFalse(t.mana_pool)

    def test_kykar_blinks_spellseeker(self):
        t = fixture()
        t.put("Kykar, Zephyr Awakener")
        p = t.put("Spellseeker")
        cast(t, "Brainstorm")
        self.assertIsNone(t.owner(p))
        self.assertIn("Spellseeker", t.delayed_returns)
        t.cleanup_effects()
        self.assertTrue(any(t.permanent_name(q) == "Spellseeker" for q in t.units(0)))

    def test_narset_limits_explicit_opponent_draw_triggers(self):
        t = fixture()
        t.put("Narset, Parter of Veils")
        t.opponent_draws(1, 3)
        self.assertEqual(t.pool_opp_draw_counts[1], 1)
        t.opponent_draws(1, 2)
        self.assertEqual(t.pool_opp_draw_counts[1], 1)

    def test_visionary_hand_limit_restored_on_departure(self):
        t = fixture()
        t.hand = ["Niv-Mizzet, Visionary"]
        self.assertTrue(t.cast_permanent("Niv-Mizzet, Visionary"))
        t.resolve_gandalf_triggers()
        p = next(q for q in t.units(0) if t.permanent_name(q) == "Niv-Mizzet, Visionary")
        self.assertTrue(t.no_max_hand)
        t.remove(p, "destroy", "test", 1)
        self.assertFalse(t.no_max_hand)

    def test_hydaelyn_blesses_other_legend(self):
        t = fixture()
        p = t.put("Venat, Heart of Hydaelyn")
        self.assertTrue(t.transform(p))
        q = t.put(GANDALF)
        before = len(t.hand)
        t.before_combat(0)
        self.assertEqual(q.plus_counters, 1)
        self.assertIn("indestructible", q.traits)
        self.assertGreater(len(t.hand), before)
