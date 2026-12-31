import unittest
from projects.gandalf.tests.test_throughput_pilot import pilot
from projects.gandalf.rules import GANDALF


class PoolCorrectionTests(unittest.TestCase):
    def cast(self, t, name):
        t.hand.append(name)
        self.assertTrue(t.cast_from_hand(name, free=True))
        t.resolve_gandalf_triggers()

    def test_rebound_recast_leaves_exile(self):
        t = pilot()
        t.put(GANDALF, commander=True)
        self.cast(t, "Quantum Misalignment")
        self.assertIn("Quantum Misalignment", t.exile)
        t.exile.remove("Quantum Misalignment")
        t.hand.append("Quantum Misalignment")
        self.assertTrue(t.cast_from_hand("Quantum Misalignment", free=True, origin="rebound"))
        t.resolve_gandalf_triggers()
        self.assertIn("Quantum Misalignment", t.graveyard)
        self.assertNotIn("Quantum Misalignment", t.exile)

    def test_sakashima_return_is_delayed(self):
        t = pilot()
        t.put(GANDALF, commander=True)
        t.hand = ["Sakashima the Impostor"]
        self.assertTrue(t.cast_permanent("Sakashima the Impostor", free=True))
        t.resolve_gandalf_triggers()
        p = next(p for p in t.units(0) if t.labels.get(p.uid) == "Sakashima the Impostor")
        self.assertTrue(t.activate_sakashima(p))
        self.assertEqual(t.owner(p), 0)
        t.end_copy_effects()
        self.assertIn("Sakashima the Impostor", t.hand)
        self.assertIsNone(t.owner(p))

    def test_sakashima_can_copy_observable_opponent(self):
        t = pilot()
        t.add(1, "unit", 8, 8, ("flying",))
        t.hand = ["Sakashima the Impostor"]
        self.assertTrue(t.cast_permanent("Sakashima the Impostor", free=True))
        t.resolve_gandalf_triggers()
        p = next(p for p in t.units(0) if t.labels.get(p.uid) == "Sakashima the Impostor")
        self.assertEqual(p.power, 8)
        self.assertIn("flying", p.traits)
        self.assertTrue(t.is_legendary_wizard(p) is False)
        self.assertIn("Legendary", t.permanent_data(p)["type_line"])

    def test_ral_ultimate_casts_without_mana(self):
        t = pilot()
        p = t.put("Ral, Monsoon Mage")
        t.transform(p)
        p.loyalty = 8
        t.hand = []
        t.library = ["Island"] * 15 + ["Stock Up"]
        t.mana_pool = []
        t.play_main(land=False)
        self.assertIn("Stock Up", t.cast_log)
        self.assertEqual(p.loyalty, 0)
        self.assertFalse(t.ral_free_exile)

    def test_ashling_chooses_blue_for_playable_spell(self):
        t = pilot()
        t.put("Ashling, Rekindled")
        t.hand = ["Quantum Misalignment"]
        t.mana_pool = list("CCCC")
        self.assertEqual(t.ashling_mana_color(), "U")
        t.mana_pool = list("UCCCC")
        t.start_main_effects()
        self.assertEqual(t.restricted_mana, [("U", "large")] * 2)

    def test_jeska_both_modes_require_commander_at_cast(self):
        t = pilot()
        t.put(GANDALF, commander=True)
        t.hand = ["Jeska's Will"]
        plan = t.plan_spell("Jeska's Will")
        self.assertEqual(set(plan.modes), {"mana", "exile"})
        t.resolve_spell("Jeska's Will", plan)
        self.assertEqual(len(t.playable_exile), 3)
        self.assertTrue(all(k in t.exile for k in t.playable_exile))

    def test_jeska_single_mode_without_commander(self):
        t = pilot()
        self.assertEqual(len(t.plan_spell("Jeska's Will").modes), 1)

    def test_flashback_prefers_payable_useful_target(self):
        t = pilot()
        t.graveyard = ["Inspired Ultimatum", "Stock Up"]
        t.mana_pool = list("UUU")
        self.assertEqual(t.flashback_target(), "Stock Up")

    def test_intuition_uses_distinct_cards_and_accounts_for_recovery(self):
        t = pilot()
        t.library = ["Mizzix's Mastery", "Stock Up", "Frantic Search", "Island"]
        pile = t.intuition_pile()
        self.assertEqual(len(pile), 3)
        self.assertEqual(len(set(pile)), 3)
        self.cast(t, "Intuition")
        self.assertEqual(len(t.hand), 1)
        self.assertEqual(len(t.graveyard), 3)  # two searched cards and Intuition

    def test_savage_beating_can_choose_combat_without_entwine(self):
        t = pilot()
        p = t.put(GANDALF, commander=True)
        p.tapped = True
        t.phase, t.active = "combat", 0
        t.mana_pool = []
        self.assertEqual(t.plan_spell("Savage Beating").modes, ("combat",))

    def test_mana_drain_noncommander_payment(self):
        t = pilot()
        t.hand = ["Mana Drain"]
        t.counter_context = (1, "spell")
        t.note("mana", player=1, cost=4, reason="spell", left=0)
        self.assertTrue(t.answer(0, "counter", "spell"))
        self.assertEqual(t.delayed_mana, 4)
