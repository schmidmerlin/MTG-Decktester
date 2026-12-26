import unittest
from test_profile_answers import inject
from profile_answers import Spell
from test_lab import low, high
from portable_updates import is_noncreature_spell


class TargetTypeTests(unittest.TestCase):
    def test_cast_types_do_not_trigger_for_creatures_or_abilities(self):
        for action in ("unit", "commander", "Aurelia", "equip", "Assault_activation"):
            self.assertFalse(is_noncreature_spell(action))
        for action in ("ramp", "engine", "remove", "combat_Sword", "combat_Assault", "Will"):
            self.assertTrue(is_noncreature_spell(action))
        self.assertFalse(is_noncreature_spell("combo", "ability"))
        self.assertFalse(is_noncreature_spell("combo", "commander"))
        self.assertTrue(is_noncreature_spell("combo", "artifact"))

    def test_artifact_creature_matches_both_types(self):
        t = low()
        x = t.add(1, "unit", 3, 3)
        x.card_types={"creature","artifact"}
        inject(t,2,"remove",Spell("Test",1,"exile","artifact"))
        self.assertTrue(t.removal_legal(2, x))
        inject(t,2,"remove",Spell("Test",1,"exile","creature"))
        self.assertTrue(t.removal_legal(2, x))
        inject(t,2,"remove",Spell("Test",1,"exile","enchantment"))
        self.assertFalse(t.removal_legal(2, x))

    def test_enchantment_creature_and_rock(self):
        t = low()
        x = t.add(1, "unit", 2, 2)
        x.card_types.add("enchantment")
        rock = t.add_rock(1)
        inject(t,2,"remove",Spell("Test",1,"destroy","enchantment"))
        self.assertTrue(t.removal_legal(2, x))
        self.assertFalse(t.removal_legal(2, rock))
        inject(t,2,"remove",Spell("Test",1,"destroy","artifact"))
        self.assertTrue(t.removal_legal(2, rock))
        t.remove(rock, "destroy", "test", 2)
        self.assertEqual(t.players[1].rocks, 0)
        self.assertIsNotNone(t.owner(x))

    def test_rock_phase_and_return(self):
        t = low()
        rock = t.add_rock(1)
        t.remove(rock, "phase", "test", 2)
        self.assertEqual(t.players[1].rocks, 0)
        t.start(1)
        self.assertEqual(t.players[1].rocks, 1)
        self.assertIsNotNone(t.owner(rock))

    def test_leading_board_breaks_equal_card_ties(self):
        for factory in (low, high):
            t = factory()
            a = t.add(1, "unit", 3, 3)
            b = t.add(2, "unit", 3, 3)
            for _ in range(4):
                t.add(2, "unit", 3, 3)
            self.assertIs(t.choose_target(3, [a, b]), b)
            self.assertIs(t.choose_target(3, [b, a]), b)

    def test_no_preference_for_pilot_seat(self):
        for factory in (low, high):
            t = factory()
            a = t.add(0, "unit", 2, 2)
            b = t.add(1, "unit", 2, 2)
            self.assertEqual(t.target_score(3, a), t.target_score(3, b))


if __name__ == "__main__":
    unittest.main()
