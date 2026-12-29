"""Focused tests for the diagnostic path, not the submitted deck."""
import unittest
from collections import Counter

from projects.zurgo.playable_adapter import ZurgoB3, b3, game, load_fixture


def table():
    t = ZurgoB3(["pilot", "aggro", "stompy", "control_combo"], 710, b3.calibrated())
    t.prepare(load_fixture())
    return t


class PaymentTests(unittest.TestCase):
    def test_colours_and_generic_are_distinct_sources(self):
        t = table()
        t.sources = [["R", False], ["W", False], ["B", True], ["R", False]]
        self.assertIsNone(t.payment("RWB"))
        t.sources[2][1] = False
        plan = t.payment("RWB", 1)
        self.assertEqual(len(set(plan)), 4)
        t.players[0].mana = 4
        t.pay_sources(plan, "test")
        self.assertIsNone(t.payment("W"))
        self.assertEqual(t.players[0].mana, 0)

    def test_large_commander_tax(self):
        t = table()
        t.sources = [["R", False], ["W", False], ["B", False]] + [["R", False] for _ in range(10)]
        self.assertEqual(len(t.payment("RWB", 10)), 13)
        self.assertIsNone(t.payment("RWB", 12))

    def test_real_land_drop_and_cast(self):
        t = table()
        t.hand = ["Plains#1"]
        t.library = ["Mountain#1"]
        t.sources = [["R", False], ["B", False]]
        t.players[0].lands = 2
        t.players[0].turns = 2
        t.own_turn()
        self.assertTrue(any(x.commander for x in t.units(0)))
        self.assertEqual(t.players[0].cmd_casts, 1)
        payment = next(e for e in t.log if e["event"] == "mana" and e["player"] == 0)
        self.assertCountEqual(payment["colors"], ["R", "W", "B"])
        self.assertEqual(t.players[0].mana, 0)

    def test_token_departure_without_zurgo_has_no_trigger(self):
        t = table()
        token = t.add(0, "unit", 1, 1, token=True)
        t.remove(token, "sacrifice", "test", 0)
        self.assertFalse(any(e["event"] == "zurgo_trigger" for e in t.log))

    def test_phasing_is_not_leaving(self):
        t = table()
        t.add(0, "unit", 3, 3, commander=True)
        token = t.add(0, "unit", 1, 1, token=True)
        t.remove(token, "phase", "test", 0)
        self.assertFalse(any(e["event"] == "zurgo_trigger" for e in t.log))


class GamePathTests(unittest.TestCase):
    def test_complete_games(self):
        for bracket, seed in [("B3", 710), ("B4", 717)]:
            with self.subTest(bracket=bracket):
                r = game(bracket, seed)
                events = r["events"]
                counts = Counter(e["event"] for e in events)
                self.assertIn(r["outcome"], ("win", "loss", "draw"))
                for event in ("cast", "mobilize", "attack", "answer", "damage", "win"):
                    self.assertGreater(counts[event], 0, event)
                self.assertTrue(any(e["event"] == "blocks" and e["blocks"] for e in events))
                self.assertTrue(any(e["event"] == "zurgo_trigger" and e["mode"] == "draw" for e in events))
                self.assertFalse(r["card_evaluation_ready"])
                self.assertEqual(r, game(bracket, seed))

    def test_end_step_drain(self):
        r = game("B4", 717)
        self.assertTrue(any(e["event"] == "zurgo_trigger" and e["mode"] == "drain"
                            and e["step"] == "end" for e in r["events"]))


if __name__ == "__main__":
    unittest.main()
