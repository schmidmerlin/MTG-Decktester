import unittest
import tempfile
from pathlib import Path

from projects.gandalf.run_pool import PoolPilot, candidates, readiness, check_run_identity
from projects.gandalf.qualify_pool import build, KEEP_TURNS
from projects.gandalf.pool_review import EXTRA_TURNS
from projects.gandalf.rules import GANDALF


def pilot():
    t = PoolPilot(seed=24)
    t.initialize_effects()
    t.library = ["Island"] * 30
    t.fixture_library = t.library
    t.playable_exile = []
    t.command = True
    t.command_casts = 0
    t.land_dropped = False
    t.phase = "main"
    t.window = "precombat"
    t.players[0].turns = 3
    t.mana_pool = list("WURC" * 10)
    return t


class DevelopmentPolicyTests(unittest.TestCase):
    def test_frozen_pool_exclusions(self):
        q = build()["cards"]
        pool = set(candidates())
        self.assertEqual(len(pool), 74)
        self.assertEqual(pool & EXTRA_TURNS, KEEP_TURNS)
        self.assertTrue(all(q[n]["drawn_wr"] is None or q[n]["drawn_wr"] >= 30 for n in pool))
        self.assertFalse(q["Raugrin Triome"]["pool_eligible"])
        self.assertNotIn("Curiosity", pool)
        self.assertTrue(readiness()["ready"])

    def test_wizard_before_finisher_in_main(self):
        t = pilot()
        t.hand = ["Adeliz, the Cinder Wind", "Time Stretch"]
        self.assertEqual(t.development_stage(), "build")
        self.assertTrue(t.hold_spell("Time Stretch"))
        t.play_main(land=False)
        self.assertTrue(any(t.permanent_name(p) == "Adeliz, the Cinder Wind" for p in t.units(0)))
        self.assertIn("Time Stretch", t.hand)

    def test_free_value_before_finish_and_no_illegal_counter(self):
        t = pilot()
        t.put(GANDALF)
        t.hand = ["Stock Up", "Time Stretch", "Swan Song"]
        self.assertEqual(t.choose_free_spell(["Stock Up", "Time Stretch", "Swan Song"], 10), "Stock Up")
        self.assertIsNone(t.choose_free_spell(["Time Stretch", "Swan Song"], 10))

    def test_finish_after_development(self):
        t = pilot()
        t.players[0].turns = 6
        for name in (GANDALF, "Adeliz, the Cinder Wind", "Balmor, Battlemage Captain"):
            t.put(name)
        t.hand = ["Time Stretch"]
        self.assertEqual(t.development_stage(), "finish")
        self.assertEqual(t.choose_free_spell(["Time Stretch"], 10), "Time Stretch")
        self.assertFalse(t.hold_spell("Time Stretch"))

    def test_no_finish_with_missing_legendary_wizards(self):
        t = pilot()
        t.players[0].turns = 7
        t.put("Adeliz, the Cinder Wind")
        self.assertEqual(t.development_stage(), "value")
        self.assertIsNone(t.choose_free_spell(["Time Stretch"], 10))

    def test_late_extra_turn_can_rebuild_after_wipe(self):
        t = pilot()
        t.players[0].turns = 8
        t.hand = ["Time Stretch"]
        self.assertEqual(t.choose_free_spell(["Time Stretch"], 10), "Time Stretch")
        self.assertFalse(t.hold_spell("Time Stretch"))

    def test_commander_held_without_payoff_in_early_game(self):
        t = pilot()
        t.hand = ["Adeliz, the Cinder Wind", "Stock Up"]
        self.assertGreater(t.permanent_score("Adeliz, the Cinder Wind"),
                           t.permanent_score(GANDALF))

    def test_tutor_prefers_legendary_wizard_during_setup(self):
        t = pilot()
        self.assertGreater(t.tutor_score("Adeliz, the Cinder Wind"),
                           t.tutor_score("Time Stretch"))

    def test_mana_development_when_land_drops_stall(self):
        t = pilot()
        t.land_dropped = True
        t.hand = ["Sol Ring", "Adeliz, the Cinder Wind"]
        self.assertGreater(t.permanent_score("Sol Ring"),
                           t.permanent_score("Adeliz, the Cinder Wind"))

    def test_resume_rejects_different_configuration(self):
        with tempfile.TemporaryDirectory() as directory:
            out = Path(directory)
            check_run_identity(out, 100, 300, False)
            check_run_identity(out, 100, 300, True)
            with self.assertRaises(ValueError):
                check_run_identity(out, 101, 300, True)
