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
