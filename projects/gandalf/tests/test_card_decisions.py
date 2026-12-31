import unittest

from projects.gandalf.tests.test_pool_cards import fixture, cast


class CardDecisionTests(unittest.TestCase):
    def test_wizardcycling_pays_discards_and_tutors_without_casting(self):
        t = fixture()
        t.hand = ["Step Through"]
        t.library = ["Island", "Adeliz, the Cinder Wind"]
        t.fixture_library = t.library
        mana = len(t.mana_pool)
        self.assertTrue(t.cycle_step_through())
        self.assertEqual(len(t.mana_pool), mana - 2)
        self.assertIn("Step Through", t.graveyard)
        self.assertIn("Adeliz, the Cinder Wind", t.hand)
        self.assertNotIn("Step Through", t.cast_log)

    def test_wizardcycling_does_not_spend_mana_with_playable_wizard(self):
        t = fixture()
        t.hand = ["Step Through", "Adeliz, the Cinder Wind"]
        self.assertFalse(t.cycle_step_through())
        self.assertIn("Step Through", t.hand)

    def test_step_through_requires_two_legal_targets(self):
        t = fixture()
        t.add(1, "unit", 4, 4)
        self.assertIsNone(t.plan_spell("Step Through"))
        q = t.add(2, "unit", 5, 5)
        q.traits = ("shroud",)
        self.assertIsNone(t.plan_spell("Step Through"))

    def test_step_through_does_not_retarget_on_resolution(self):
        t = fixture()
        a = t.add(1, "unit", 4, 4)
        b = t.add(2, "unit", 5, 5)
        plan = t.plan_spell("Step Through")
        self.assertIsNotNone(plan)
        a.traits = ("shroud",)
        c = t.add(3, "unit", 8, 8)
        t.resolve_spell("Step Through", plan)
        self.assertIsNotNone(t.owner(a))
        self.assertIsNone(t.owner(b))
        self.assertIsNotNone(t.owner(c))

    def test_gifts_recovery_changes_grave_value(self):
        t = fixture()
        self.assertEqual(t.gift_grave_value("Jeskai Revelation", (), ()), 0)
        self.assertGreater(t.gift_grave_value("Jeskai Revelation",
                           ("Mizzix's Mastery",), ()), 0)
        self.assertGreater(t.gift_grave_value("Jeskai Revelation",
                           ("Flashback",), ()), 0)

    def test_gifts_distinct_cards_and_adversarial_split(self):
        t = fixture()
        t.library = ["Mizzix's Mastery", "Flashback", "Jeskai Revelation",
                     "Jeska's Will", "Island", "Island"]
        t.fixture_library = t.library
        pile = t.gift_pile()
        self.assertEqual(len(pile), len(set(pile)))
        self.assertLessEqual(len(pile), 4)
        score, hand, grave = t.gift_split(pile)
        self.assertEqual(len(grave), min(2, len(pile)))
        self.assertEqual(set(hand) | set(grave), set(pile))
        cast(t, "Gifts Ungiven")
        self.assertTrue(any(e["event"] == "gifts_pile" for e in t.log))

    def test_brain_freeze_storm_copies_mill_three_each(self):
        t = fixture()
        t.cast_this_turn = ["Stock Up", "Frantic Search"]
        cast(t, "Brain Freeze")
        self.assertEqual(sum(e["event"] == "copy_spell" and e.get("card") == "Brain Freeze"
                             for e in t.log), 2)
        self.assertEqual(sum(t.opponent_library.values()), 270 - 9)

    def test_dragonstorm_storm_exhausts_available_dragons(self):
        t = fixture()
        t.library = ["Niv-Mizzet, Parun", "Niv-Mizzet, the Firemind"]
        t.fixture_library = t.library
        t.cast_this_turn = ["Stock Up", "Frantic Search"]
        cast(t, "Dragonstorm")
        dragons = [t.permanent_name(p) for p in t.units(0)
                   if t.has_type(p, "Dragon")]
        self.assertCountEqual(dragons, ["Niv-Mizzet, Parun", "Niv-Mizzet, the Firemind"])
        self.assertNotIn("Niv-Mizzet, Parun", t.cast_log)
