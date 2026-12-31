import unittest
from projects.gandalf.throughput_loop_policy import LoopSafePilot


class ExpropriateTests(unittest.TestCase):
    def setUp(self):
        self.t = LoopSafePilot()
        from projects.gandalf.run_fixed_baseline import reference
        self.t.load_deck(reference())

    def test_one_time_vote_and_best_permanent_per_opponent(self):
        t = self.t
        weak = t.add(1, "unit", 1, 1)
        strong = t.add(1, "engine")
        second = t.add(2, "unit", 5, 5)
        third = t.add(3, "mana_rock")
        t.resolve_spell("Expropriate", t.plan_spell("Expropriate"))
        self.assertEqual(t.extra_turns, [0])
        self.assertEqual(t.owner(weak), 1)
        for p in (strong, second, third):
            self.assertEqual(t.owner(p), 0)
        self.assertEqual([e["vote"] for e in t.log if e["event"] == "expropriate_vote"],
                         ["time", "money", "money", "money"])
        self.assertEqual(t.owner(strong), 0)

    def test_empty_or_eliminated_opponents_do_not_supply_permanents(self):
        t = self.t
        t.players[3].alive = False
        t.add(3, "engine")
        t.resolve_spell("Expropriate", t.plan_spell("Expropriate"))
        self.assertEqual(t.extra_turns, [0])
        self.assertFalse(any(e["event"] == "expropriate_control" for e in t.log))

    def test_free_cast_and_exile(self):
        t = self.t
        t.put("Gandalf, Party Guest")
        t.put("Balmor, Battlemage Captain")
        t.put("Kaza, Roil Chaser")
        t.put("Azami, Lady of Scrolls")
        t.put("Jori En, Ruin Diver")
        t.hand = ["Expropriate"]
        self.assertTrue(t.cast_from_hand("Expropriate", free=True))
        t.resolve_gandalf_triggers()
        self.assertIn("Expropriate", t.exile)
        self.assertNotIn("Expropriate", t.graveyard)
        self.assertEqual(t.extra_turns, [0])
