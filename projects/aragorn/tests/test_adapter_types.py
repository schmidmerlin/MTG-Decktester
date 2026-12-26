import unittest
from run_current import Four
from bridge import Hero


class AdapterTypeTests(unittest.TestCase):
    def test_destroy_one_opponent_rock(self):
        t = Four(25100000, ["artifacts", "board", "control"])
        a = t.add_rock(1)
        b = t.add_rock(1)
        t.pull()
        t.g.destroyrock("test artifact removal")
        self.assertEqual(t.players[1].rocks, 1)
        self.assertEqual(t.g.rocks[0], 1)
        self.assertEqual(sum(t.owner(x) is not None for x in (a, b)), 1)
        t.push()
        self.assertEqual(t.players[1].rocks, 1)

    def test_artifact_removal_can_hit_artifact_creature(self):
        t = Four(25100000, ["artifacts", "board", "control"])
        x = t.add(1, "unit", 3, 3)
        x.card_types = {"artifact", "creature"}
        t.g.destroyrock("test artifact removal")
        self.assertIsNone(t.owner(x))


if __name__ == "__main__":
    unittest.main()
