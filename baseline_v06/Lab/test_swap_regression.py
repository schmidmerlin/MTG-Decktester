import unittest
from collections import Counter
from swap_regression import fit


class RegressionTests(unittest.TestCase):
    def test_recovers_relative_direction(self):
        # One slot is exchanged between A and B, with the same pod and seat.
        rows = []
        for card, wins in (("A", 25), ("B", 65)):
            for i in range(100):
                rows.append((Counter([card]), int(i < wins), "0", ("x", "y", "z")))
        result = fit(rows, Counter(["A"]))
        scores = {r["card"]: r["reference_delta_pp"] for r in result["cards"]}
        self.assertTrue(result["converged"])
        self.assertGreater(scores["B"], scores["A"])

    def test_rejects_invalid_penalty(self):
        with self.assertRaises(ValueError):
            fit([], Counter(), penalty=0)


if __name__ == "__main__":
    unittest.main()

class AssessmentTests(unittest.TestCase):
    def test_uncertainty_and_reference_scale(self):
        from swap_regression import assess
        rows, seeds = [], []
        for i in range(80):
            for name, wins in (("A", 24), ("B", 48)):
                rows.append((Counter([name]), int(i < wins), "0", ("x", "y", "z")))
                seeds.append(i)
        result = assess(rows, seeds, Counter(["A"]), repeats=20)
        tags = {r["card"]: r["tag"] for r in result["cards"]}
        self.assertEqual(tags, {"A": "Weak", "B": "Strong"})
        self.assertEqual(result["bootstrap"]["seed_clusters"], 80)

class StressTests(unittest.TestCase):
    def test_contrast_requires_support(self):
        from stress_report import contrast
        ref = {"A": [100, 20, 100, 50, 30, 10]}
        stress = {"A": [100, 70, 100, 40, 40, 25]}
        self.assertGreater(contrast(ref, stress)[0]["change_pp"], 0)
        self.assertEqual(contrast(ref, stress, minimum=101), [])

class VariantTests(unittest.TestCase):
    def test_random_swaps_allow_lands(self):
        from swap_variants import variant
        deck = {"commander": {"name": "C"},
                "cards": [{"name": "Land", "kind": "land", "count": 4}]}
        board = [{"name": "Spell", "kind": "draw", "count": 2}]
        result, log = variant(deck, board, 42, 2)
        self.assertEqual(sum(c["count"] for c in result["cards"]), 4)
        self.assertTrue(all(n.startswith("Land#") for n in log["removed"]))
        self.assertTrue(all(n.startswith("Spell#") for n in log["added"]))
        self.assertEqual(variant(deck, board, 42, 2), (result, log))
