import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "baseline_v06/Lab"))
from core import Piece
from projects.sarkhan.rules import dragon_reduction, snapshot, apply_sarkhan_copy, restore_sarkhan


class SarkhanRulesTest(unittest.TestCase):
    def test_reduction_requires_dragon_and_source(self):
        self.assertEqual(dragon_reduction("Legendary Creature — Dragon", sarkhan_present=True), 1)
        self.assertEqual(dragon_reduction("Creature — Human", sarkhan_present=True), 0)
        self.assertEqual(dragon_reduction("Creature — Dragon", sarkhan_present=False), 0)

    def test_copy_preserves_tapped_commander_and_stat_modifiers(self):
        source = Piece(1, "unit", 4, 5, tapped=True, commander=True,
                       base_power=2, base_tough=2)
        dragon = Piece(2, "unit", 9, 9, ("flying",), base_power=6,
                       base_tough=6, base_traits=("flying",), card_types={"creature"})
        original = snapshot(source, "Sarkhan, Soul Aflame")
        apply_sarkhan_copy(source, snapshot(dragon, "Dragon"))
        self.assertEqual((source.power, source.tough), (8, 9))
        self.assertTrue(source.tapped and source.commander)
        self.assertEqual(source.traits, ("flying",))
        restore_sarkhan(source, original)
        self.assertEqual((source.power, source.tough), (4, 5))
        self.assertTrue(source.tapped and source.commander)


if __name__ == "__main__":
    unittest.main()
