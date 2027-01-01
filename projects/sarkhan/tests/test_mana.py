import unittest
from projects.sarkhan.mana import enters_tapped, fetch_targets, land_colors, restricted_sources


class ManaTest(unittest.TestCase):
    def test_basic_vs_land_types(self):
        self.assertEqual(enters_tapped("Scorched Geyser", ["Steam Vents", "Island"]), (True, 0))
        self.assertEqual(enters_tapped("Scorched Geyser", ["Island", "Mountain"]), (False, 0))

    def test_fetch_targets(self):
        library = ["Island", "Mountain", "Steam Vents", "Scorched Geyser", "Command Tower"]
        self.assertEqual(fetch_targets("Prismatic Vista", library), library[:2])
        self.assertEqual(fetch_targets("Scalding Tarn", library), library[:4])

    def test_conditional_colors(self):
        self.assertEqual(land_colors("Riverpyre Verge", ["Island"]), "RU")
        self.assertEqual(land_colors("Riverpyre Verge", ["Command Tower"]), "R")

    def test_restricted_mana(self):
        self.assertEqual(restricted_sources("Haven of the Spirit Dragon", 1)[1].restriction,
                         "creature:Dragon")
