import unittest
from projects.gandalf.strategy import StrategicPilot
from projects.gandalf.rules import GANDALF
from projects.gandalf.tests.test_card_paths import fixture
from projects.gandalf.pilot_review import TracedBaseline, selected, historical
from projects.gandalf.run_b3 import game


def strategic_fixture():
    t = StrategicPilot(seed=24)
    f = fixture()
    t.initialize_effects()
    t.library = list(f.library)
    t.fixture_library = t.library
    t.command = True
    t.command_casts = 0
    t.playable_exile = []
    t.land_dropped = False
    t.phase = "main"
    t.window = "precombat"
    t.players[0].turns = 3
    t.mana_pool = list("WURC" * 20)
    return t


class StrategicTests(unittest.TestCase):
    def test_reserve_only_legal_payoff_and_release_postcombat(self):
        t = strategic_fixture()
        t.put(GANDALF)
        t.put("Adeliz, the Cinder Wind")
        t.add(1, "unit", 4, 4)
        t.hand = ["Stock Up", "Swan Song", "Flame of Anor"]
        self.assertEqual(t.reserve_for_combat(), "Flame of Anor")
        self.assertTrue(t.hold_spell("Flame of Anor"))
        self.assertFalse(t.hold_spell("Stock Up"))
        t.window = "postcombat"
        self.assertIsNone(t.reserve_for_combat())
        self.assertFalse(t.hold_spell("Flame of Anor"))

    def test_no_reserve_without_gandalf_or_legal_mana_value(self):
        t = strategic_fixture()
        t.hand = ["Stock Up"]
        self.assertIsNone(t.reserve_for_combat())
        t.put(GANDALF)
        self.assertIsNone(t.reserve_for_combat())
        t.put("Adeliz, the Cinder Wind")
        self.assertEqual(t.reserve_for_combat(), "Stock Up")

    def test_reaction_pays_and_fires_cast_triggers(self):
        t = strategic_fixture()
        t.mana_pool = ["W"]
        t.hand = ["Swords to Plowshares"]
        t.put("Archmage Emeritus")
        t.sync_answers()
        self.assertTrue(t.can_spend(0, 2))
        self.assertTrue(t.answer(0, "remove", "combat"))
        self.assertTrue(any(e["event"] == "cast" and e.get("card") == "Swords to Plowshares" for e in t.log))
        self.assertIn("Swords to Plowshares", t.graveyard)
        self.assertTrue(any(e["event"] == "access" and e.get("source") == "Archmage Emeritus" for e in t.log))

    def test_trigger_order_treasure_before_draw(self):
        t = strategic_fixture()
        t.put("Storm-Kiln Artist")
        t.put("Archmage Emeritus")
        t.hand = ["Stock Up"]
        self.assertTrue(t.cast_from_hand("Stock Up", free=True))
        labels = [p.label for p in reversed(t.pending_gandalf)]
        self.assertLess(labels.index("Storm-Kiln Artist"), labels.index("Archmage Emeritus"))

    def test_development_prefers_engine_without_payoff(self):
        t = strategic_fixture()
        t.hand = []
        self.assertGreater(t.permanent_score("Archmage Emeritus"), t.permanent_score(GANDALF))

    def test_baseline_trace_replays_historical_outcome(self):
        seed = selected()[0]
        g = game(seed, (seed-920000) % 4, TracedBaseline)
        old = next(r for r in historical() if r["seed"] == seed)
        self.assertEqual(g["outcome"], old["outcome"])
        self.assertTrue(g["decisions"])

    def test_combat_response_removes_actual_attacker(self):
        t = strategic_fixture()
        t.hand = ["Swords to Plowshares"]
        t.mana_pool = ["W"]
        t.players[1].turns = 2
        t.add(1, "unit", 8, 8, ("flying",)).entered = 1
        t.active = 1
        t.sync_answers()
        t.combat(1)
        self.assertTrue(any(e["event"] == "cast" and e.get("reason") == "response:combat"
                            for e in t.log))
        self.assertFalse(t.units(1))

    def test_reservation_does_not_inspect_library(self):
        t = strategic_fixture()
        t.put(GANDALF)
        t.put("Adeliz, the Cinder Wind")
        t.hand = ["Stock Up", "Frantic Search"]
        before = t.reserve_for_combat()
        t.library = ["Niv-Mizzet, Parun"] * 20
        self.assertEqual(t.reserve_for_combat(), before)

    def test_commander_evaluation_includes_its_own_legend(self):
        t = strategic_fixture()
        t.put("Adeliz, the Cinder Wind")
        t.hand = ["Distant Melody"]
        self.assertFalse(t.free_candidates())
        self.assertEqual(t.free_candidates(extra_legend=1)[0][1], "Distant Melody")
        self.assertGreater(t.permanent_score(GANDALF), 9)
