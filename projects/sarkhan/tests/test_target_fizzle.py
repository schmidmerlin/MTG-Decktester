import unittest

from projects.sarkhan.testboard_pilot import TestboardPilot


class TargetFizzleTest(unittest.TestCase):
    def setUp(self):
        self.t = TestboardPilot(seed=10)
        self.t.load_deck(["Island"] * 50 + ["Mountain"] * 49)

    def test_targeted_spells_with_no_remaining_targets(self):
        for spell in ("Reality Shift", "Rapid Hybridization", "Resculpt",
                      "Cyclonic Rift", "Sink into Stupor", "Shatterskull Smashing"):
            with self.subTest(spell=spell):
                self.assertIsNone(self.t.winner)
                self.t.resolve_spell(spell)

    def test_reality_shift_with_only_illegal_targets(self):
        self.t.add(1, "unit", 3, 3, ("hexproof",))
        self.t.resolve_spell("Reality Shift")
        self.assertEqual(len(self.t.units(1)), 1)


if __name__ == "__main__":
    unittest.main()
