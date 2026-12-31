"""Deterministic V1 game-path tests, including costs and negative cases."""
import unittest
from projects.gandalf.tests.test_card_paths import fixture
from projects.gandalf.rules import GANDALF
from projects.gandalf.run_b3 import deck
from projects.gandalf.mana import FETCH, fetch_targets, enters_tapped


class V1Paths(unittest.TestCase):
    def cast(self, t, key, free=True):
        t.hand.append(key)
        self.assertTrue(t.cast_from_hand(key, free=free), key)
        t.resolve_gandalf_triggers()

    def test_pyromancer(self):
        t = fixture()
        t.hand = ["Island", "Stock Up"]
        self.cast(t, "Path of the Pyromancer")
        self.assertEqual(len(t.hand), 3)
        self.assertIn("Island", t.graveyard)
        self.assertEqual(t.mana_pool.count("R"), 22)

    def test_wheels(self):
        for card, count in (("Wheel of Fortune", 7), ("Tolarian Winds", 2)):
            with self.subTest(card=card):
                t = fixture()
                t.hand = ["Island", "Stock Up"]
                self.cast(t, card)
                self.assertEqual(len(t.hand), count)
                self.assertIn("Island", t.graveyard)

    def test_chart_and_tutors(self):
        t = fixture()
        t.hand = ["Island"]
        self.cast(t, "Chart a Course")
        self.assertEqual(len(t.hand), 2)
        self.assertEqual(len(t.graveyard), 2)
        t = fixture()
        t.library = t.fixture_library = ["Chart a Course", "Frantic Search"]
        self.cast(t, "Personal Tutor")
        self.assertEqual(t.library[-1], "Chart a Course")

    def test_high_tide_and_silence(self):
        t = fixture()
        t.play_land_face("Island")
        self.cast(t, "High Tide")
        self.assertTrue(any("UU" in s.outputs for s in t.land_sources()))
        self.cast(t, "Silence")
        self.assertTrue(t.silenced)
        t.cleanup_effects()
        self.assertFalse(t.silenced)
        self.assertFalse(t.high_tides)

    def test_great_train_additional_cost_and_timing(self):
        t = fixture()
        t.put(GANDALF)
        t.phase, t.active = "combat", 0
        self.cast(t, "Great Train Heist")
        self.assertEqual(t.extra_combats, 1)
        self.assertIn("first", t.units(0)[0].traits)
        self.assertTrue(t.heist_targets)
        t = fixture()
        t.phase = "main"
        self.cast(t, "Great Train Heist")
        self.assertEqual(t.extra_combats, 0)
        t = fixture()
        t.mana_pool = []
        t.phase, t.active = "combat", 0
        t.hand = ["Great Train Heist"]
        self.assertFalse(t.cast_from_hand("Great Train Heist", free=True))
        self.assertIn("Great Train Heist", t.hand)

    def test_savage_beating_requires_combat_and_entwine_payment(self):
        t = fixture()
        t.hand = ["Savage Beating"]
        self.assertFalse(t.cast_from_hand("Savage Beating", free=True))
        t.phase, t.active = "combat", 0
        t.put(GANDALF)
        self.assertTrue(t.cast_from_hand("Savage Beating", free=True))
        t.resolve_gandalf_triggers()
        self.assertEqual(t.extra_combats, 1)
        self.assertIn("double", t.units(0)[0].traits)
        t = fixture()
        t.mana_pool = []
        t.phase, t.active = "combat", 0
        t.put(GANDALF)
        self.cast(t, "Savage Beating")
        self.assertEqual(t.extra_combats, 0)
        self.assertIn("double", t.units(0)[0].traits)

    def test_massimo_links_and_casts_copy_on_hit(self):
        t = fixture()
        t.graveyard = ["Brainstorm"]
        p = t.put("Massimo, the Magician")
        t.on_enter(p)
        t.resolve_gandalf_triggers()
        self.assertIn("Brainstorm", t.exile)
        self.assertEqual(t.massimo_links[p.uid], ["Brainstorm"])
        t.after_damage_step(0, [(p, 1, 2)], 1, None)
        self.assertTrue(any(e["event"] == "cast" and e.get("card") == "Brainstorm" for e in t.log))
        self.assertIn("Brainstorm", t.exile)

    def test_emry_mill_and_affinity(self):
        t = fixture()
        p = t.put("Emry, Lurker of the Loch")
        before = len(t.library)
        t.on_enter(p)
        t.resolve_gandalf_triggers()
        self.assertEqual(len(t.library), before - 4)
        t.put("Arcane Signet")
        t.mana_pool = list("U")
        self.assertTrue(t.pay_cost("{2}{U}", card="Emry, Lurker of the Loch"))

    def test_kwain_tithe_and_sculpture(self):
        t = fixture()
        p = t.put("Kwain, Itinerant Meddler")
        t.put("Smothering Tithe")
        t.players[0].turns += 1
        t.use_utility()
        t.resolve_gandalf_triggers()
        self.assertTrue(p.tapped)
        self.assertTrue(any(t.permanent_name(q) == "@Treasure" for q in t.pieces(0)))
        q = t.put_sculpture()
        t.refresh_stats()
        self.assertEqual((q.power, q.tough), (1, 1))

    def test_sygg_enter_and_transform(self):
        t = fixture()
        p = t.put("Sygg, Wanderwine Wisdom")
        t.on_enter(p)
        t.resolve_gandalf_triggers()
        self.assertIn(p.uid, t.sygg_draw)
        t.start_main_effects()
        t.resolve_gandalf_triggers()
        self.assertEqual(p.face, 1)
        self.assertEqual(t.wizard_count(legendary=True), 0)

    def test_surge_and_sundering(self):
        t = fixture()
        p = t.put(GANDALF)
        t.graveyard = ["Frantic Search"]
        self.cast(t, "Surge to Victory")
        self.assertEqual(p.power, 6)
        t.after_damage_step(0, [(p, 1, 2)], 1, None)
        self.assertTrue(any(e["event"] == "cast" and e.get("card") == "Frantic Search" for e in t.log))
        t = fixture()
        t.players[1].lands = 3
        self.cast(t, "Sundering Eruption")
        self.assertTrue(t.no_nonflying_blocks)
        self.assertIn("Sundering Eruption", t.graveyard)

    def test_fetches_and_turbulent_lands(self):
        for name in FETCH:
            with self.subTest(card=name):
                self.assertTrue(fetch_targets(name, ["Island", "Mountain", "Plains", "Tundra", "Plateau"]))
        for name in ("Turbulent Springs", "Turbulent Shore"):
            self.assertEqual(enters_tapped(name, [], opponent_lands=7), (True, 0))
            self.assertEqual(enters_tapped(name, [], opponent_lands=8), (False, 0))

    def test_mizzix_overload_only_when_paid(self):
        t = fixture()
        t.graveyard = ["Frantic Search", "Stock Up", "Chart a Course"]
        t.hand = ["Mizzix's Mastery"]
        self.assertTrue(t.cast_from_hand("Mizzix's Mastery"))
        t.resolve_gandalf_triggers()
        self.assertTrue(all(k in t.exile for k in ("Frantic Search", "Stock Up", "Chart a Course")))
        t = fixture()
        t.graveyard = ["Frantic Search", "Stock Up", "Chart a Course"]
        t.hand = ["Mizzix's Mastery"]
        self.assertTrue(t.cast_from_hand("Mizzix's Mastery", free=True))
        t.resolve_gandalf_triggers()
        self.assertEqual(len(set(t.exile) & {"Frantic Search", "Stock Up", "Chart a Course"}), 1)

    def test_restricted_mana_and_ashling_transform(self):
        t = fixture()
        p = t.put("Ashling, Rekindled")
        t.start_main_effects()
        self.assertEqual(p.face, 1)
        self.assertEqual(len(t.restricted_mana), 2)
        t.mana_pool = []
        self.assertTrue(t.can_pay("{1}{R}", card="Path of the Pyromancer"))
        self.assertFalse(t.can_pay("{R}", card="High Tide"))
        self.assertFalse(t.pay_cost("{R}"))
        self.assertTrue(t.pay_cost("{R}", card="Path of the Pyromancer"))
        self.assertEqual(len(t.restricted_mana), 1)

    def test_sygg_protection_and_stenn_blink(self):
        t = fixture()
        p = t.put("Sygg, River Guide")
        self.assertTrue(t.intercept(1, "removal", [p]))
        self.assertTrue(getattr(p, "protection_color", None))
        t = fixture()
        p = t.put("Stenn, Paranoid Partisan")
        self.assertTrue(t.intercept(1, "removal", [p]))
        self.assertIn("Stenn, Paranoid Partisan", t.exile)
        t.cleanup_effects()
        self.assertTrue(any(t.permanent_name(q) == "Stenn, Paranoid Partisan" for q in t.pieces(0)))

    def test_emperor_mana_is_restricted(self):
        t = fixture()
        p = t.put("The Emperor of Palamecia")
        p.entered = 0
        t.mana_pool = []
        t.restricted_mana = [("U", "noncreature")]
        self.assertTrue(t.can_pay("{U}", card="High Tide"))
        self.assertFalse(t.can_pay("{U}", card=GANDALF))
        self.assertFalse(t.pay_cost("{U}"))
        self.assertTrue(t.pay_cost("{U}", card="High Tide"))

    def test_minamo_untaps_legend(self):
        t = fixture()
        t.play_land_face("Minamo, School at Water's Edge")
        p = t.put("Kwain, Itinerant Meddler")
        p.entered = 0
        p.tapped = True
        t.hand = ["Island"] * 5
        t.use_utility()
        self.assertFalse(p.tapped)

    def test_every_selected_card_game_path(self):
        from projects.gandalf.rules import spell_type
        from projects.gandalf.spell_policy import COUNTERS
        names = deck()["Commander"] + deck()["Maindeck"]
        for name in dict.fromkeys(names):
            with self.subTest(card=name):
                t = fixture()
                t.counter_development = lambda *args: False
                t.put(GANDALF)
                t.put("Balmor, Battlemage Captain")
                t.play_land_face("Island")
                t.graveyard = ["Frantic Search", "Stock Up"]
                for i in range(1, 4):
                    t.add(i, "unit", 5, 5)
                    t.players[i].stock = 5
                    t.players[i].lands = 3
                typ = set(spell_type(t.data[name]).split())
                if "Land" in typ:
                    self.assertTrue(t.play_land_face(name, pay_life=True, chosen_type="Wizard"))
                elif name in COUNTERS:
                    t.hand = [name]
                    self.assertTrue(t.answer(0, "counter", "spell"))
                elif name == "Deflecting Swat":
                    t.hand = [name]
                    self.assertTrue(t.intercept(1, "removal", [t.units(0)[0]]))
                elif typ & {"Instant", "Sorcery"}:
                    if name in ("Savage Beating", "Great Train Heist"):
                        t.phase, t.active = "combat", 0
                    t.hand = [name, "Island"]
                    self.assertTrue(t.cast_from_hand(name, free=True))
                    t.resolve_gandalf_triggers()
                    self.assertTrue(any(e["event"] == "resolution" and e.get("card") == name
                                        and e.get("success") for e in t.log))
                else:
                    t.hand = [name] if name != GANDALF else []
                    self.assertTrue(t.cast_permanent(name, command=name == GANDALF))
                    t.resolve_gandalf_triggers()
                    self.assertTrue(any(t.permanent_name(p) == name for p in t.pieces(0)))

    def test_deck_legality_and_counts(self):
        t = fixture()
        names = deck()["Commander"] + deck()["Maindeck"]
        self.assertEqual(len(names), 100)
        for n in names:
            with self.subTest(card=n):
                self.assertEqual(t.data[n]["legalities"]["commander"], "legal")
                self.assertFalse(set(t.data[n]["color_identity"]) - set("WUR"))
        t.load_deck(deck()["Maindeck"])
        self.assertEqual(len(t.library) + len(t.hand), 99)
