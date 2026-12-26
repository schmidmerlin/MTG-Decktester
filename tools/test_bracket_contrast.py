import unittest
from bracket_contrast import contrast, effect_scales, effect_colour, METRICS


def group(wins):
    return dict(conditions={"deck_sha256": "same"}, base=50,
                stats={name: {m: [100, w] for m in METRICS} for name, w in wins.items()})


class ContrastTests(unittest.TestCase):
    def test_difference_uses_standardized_effects(self):
        a, b = group({"A": 60, "B": 40}), group({"A": 70, "B": 30})
        rows = {r["card"]: r for r in contrast(a, b)}
        self.assertAlmostEqual(rows["A"]["drawn_abs"], 0.0)
        self.assertEqual(rows["A"]["rank_sum"], rows["B"]["rank_sum"])
        self.assertEqual(effect_scales(a, b)["drawn"]["b3"]["cards"], 2)

    def test_reversal_has_large_contrast(self):
        a, b = group({"A": 60, "B": 40}), group({"A": 40, "B": 60})
        rows = {r["card"]: r for r in contrast(a, b)}
        self.assertAlmostEqual(rows["A"]["drawn_abs"], 2 ** .5)

    def test_colour_scale(self):
        self.assertEqual(effect_colour(0), "#ffffff")
        self.assertEqual(effect_colour(3), effect_colour(10))
        self.assertEqual(effect_colour(-3), effect_colour(-10))
        self.assertNotEqual(effect_colour(-1), effect_colour(1))

    def test_zero_scale_is_missing(self):
        a = group({"A": 50, "B": 50})
        self.assertIsNone(contrast(a, a)[0]["rank_sum"])

    def test_low_sample_excluded(self):
        a, b = group({"A": 60, "B": 40, "C": 50}), group({"A": 70, "B": 30, "C": 50})
        a["stats"]["C"]["drawn"] = [2, 1]
        rows = {r["card"]: r for r in contrast(a, b)}
        self.assertIsNone(rows["C"]["drawn_abs"])
        self.assertIsNone(rows["C"]["rank_sum"])


if __name__ == "__main__":
    unittest.main()
