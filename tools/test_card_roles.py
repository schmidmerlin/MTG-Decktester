from collections import Counter
import unittest
from card_roles import build_registry
from analyse_card_roles import roles, summarize
from package_events import cast_contexts


class RolePrototypeTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.registry = build_registry()

    def test_deck_and_hierarchy(self):
        self.assertEqual(len(self.registry), 100)
        self.assertTrue({"mana_creature", "ramp"}.issubset(self.registry["Bloom Tender"]["tags"]))
        self.assertIn("variable_mana_creature", roles("Bloom Tender", self.registry))
        self.assertNotIn("variable_mana_creature", roles("Birds of Paradise", self.registry))
        self.assertIn("conditional_mana_creature", roles("Delighted Halfling", self.registry))
        self.assertIn("commander", roles("Aragorn, the Uniter", self.registry))
        self.assertIn("intruder", roles("Intruder Alarm", self.registry))
        self.assertIn("interaction", roles("Swan Song", self.registry))

    def test_printed_colours_are_not_mana_output(self):
        self.assertEqual(self.registry["Avacyn's Pilgrim"]["colors"], ["G"])
        self.assertEqual(self.registry["Avacyn's Pilgrim"]["mana_output"][2], "W")
        self.assertEqual(self.registry["Aragorn, the Uniter"]["colors"], list("WURG"))
        self.assertEqual(self.registry["Roaming Throne"]["colors"], [])
        self.assertEqual(self.registry["Noble Hierarch"]["colors"], ["G"])

    def test_cast_boundary_excludes_later_entries(self):
        events = [
            dict(kind="entered", id=1, card="Bloom Tender"),
            dict(kind="cast", card="Intruder Alarm"),
            dict(kind="left", id=1),
            dict(kind="cast", card="Aragorn, the Uniter"),
        ]
        contexts = list(cast_contexts(events))
        self.assertEqual(contexts[0][1], {"Bloom Tender"})
        self.assertEqual(contexts[1][1], set())

    def test_summary_counts_casts_and_distinct_games(self):
        rows = [(1, "Overwhelming Stampede", 5, 4, 2, 4, 4, 1,
                 Counter(mana_creature=1), False, False)] * 2
        match = [r for r in summarize(rows, self.registry)
                 if r["focal"] == "finisher" and r["board"] == "mana_creature"]
        self.assertEqual((match[0]["casts"], match[0]["games"], match[0]["wins"]), (2, 1, 2))


if __name__ == "__main__":
    unittest.main()
