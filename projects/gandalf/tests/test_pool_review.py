import unittest
from projects.gandalf.pool_review import zones, data, inventory, select, legal_deck
from projects.gandalf.tests.test_card_paths import fixture
from projects.gandalf.mana import FETCH, fetch_targets


class PoolReviewTests(unittest.TestCase):
    def test_pool_and_constraints(self):
        z = zones()
        main = z["Maindeck"]
        rows = inventory()
        self.assertTrue(legal_deck(main))
        self.assertEqual(len(rows), len({r["card"] for r in rows}))
        cards = data()
        for row in rows:
            self.assertIn(row["card"], cards)
            if row["eligible"]:
                self.assertEqual(cards[row["card"]]["legalities"]["commander"], "legal")
                self.assertFalse(set(cards[row["card"]]["color_identity"]) - set("WUR"))
        pool = [r["card"] for r in rows if r["eligible"] and not r["original_main"]]
        for seed in range(100):
            v = select(main, pool, seed)
            self.assertTrue(legal_deck(v["main"]))
            self.assertEqual(len(v["added"]), 10)
            self.assertEqual(len(v["removed"]), 10)

    def test_constraints_reject_fast_mana_and_extra_turn_chain(self):
        main = zones()["Maindeck"]
        self.assertFalse(legal_deck(main[1:] + ["Chrome Mox"]))
        x = main[1:] + ["Time Warp"]
        y = [n for n in x if n != x[0]] + ["Time Stretch"]
        self.assertFalse(legal_deck(y))

    def test_marsh_flats_finds_only_matching_lands(self):
        self.assertEqual(FETCH["Marsh Flats"], {"Plains", "Swamp"})
        self.assertEqual(fetch_targets("Marsh Flats", ["Island", "Plains", "Hallowed Fountain"]),
                         ["Plains", "Hallowed Fountain"])
        t = fixture()
        t.data.update(data())
        t.library = ["Island", "Plains", "Hallowed Fountain"]
        t.fixture_library = t.library
        self.assertTrue(t.play_land_face("Marsh Flats"))
        self.assertNotIn("Marsh Flats", [t.land_name(p) for p in t.own_lands()])
        self.assertTrue(any(t.land_name(p) in ("Plains", "Hallowed Fountain") for p in t.own_lands()))

    def test_fetch_counts_as_access_and_play_until_t4(self):
        from projects.gandalf.run_pool import observations
        t = fixture()
        t.data.update(data())
        t.library = ["Plains"]
        t.fixture_library = t.library
        t.players[0].turns = 4
        self.assertTrue(t.play_land_face("Marsh Flats"))
        seen = observations({"events": t.log}, {"Marsh Flats", "Plains"})
        self.assertIn("Plains", seen["drawn"])
        self.assertIn("Plains", seen["played"])
        self.assertIn("Plains", seen["t4"])

    def test_turbulent_land_counts_all_opponents_lands(self):
        t = fixture()
        for i in range(1, 4):
            t.players[i].lands = 3
        self.assertTrue(t.play_land_face("Turbulent Shore"))
        self.assertFalse(t.own_lands()[0].tapped)
