import unittest
import run_b3


class FlarePaymentTest(unittest.TestCase):
    def test_cradle_after_sacrifice(self):
        # Regression seed for a stale Cradle output after paying Flare's cost.
        game = run_b3.one(2360)
        self.assertNotEqual(game["outcome"], "error", game.get("error"))


if __name__ == "__main__":
    unittest.main()
