import unittest
from projects.sarkhan.cost_rules import reduction
from projects.gandalf.mana import casting_cost
from projects.sarkhan.rules import COMMANDER


class CostTest(unittest.TestCase):
    def test_reductions_stack_and_do_not_remove_colored_mana(self):
        n = reduction("Test", "Creature — Dragon", "R",
                      [COMMANDER, "Dragonlord's Servant", "Dragonspeaker Shaman",
                       "Ruby Medallion", "Urza's Incubator"],
                      chosen_types={"Urza's Incubator": "Dragon"})
        self.assertEqual(n, 7)
        self.assertEqual(casting_cost("{5}{R}{R}", reduction=n)[0], ("R", "R"))

    def test_chosen_type_required(self):
        self.assertEqual(reduction("Test", "Creature — Dragon", "U",
                                   ["Urza's Incubator"], chosen_types={"Urza's Incubator": "Wizard"}), 0)

    def test_blashphemous_and_cavern(self):
        self.assertEqual(reduction("Blasphemous Act", "Sorcery", "R", [], creature_count=8), 8)
        self.assertEqual(reduction("Cavern-Hoard Dragon", "Creature — Dragon", "R", [],
                                   opponent_artifacts=[2, 5, 3]), 5)
