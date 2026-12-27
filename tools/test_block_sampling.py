import json
import random
import tempfile
import unittest
from pathlib import Path

from block_sampling import execute_blocks, recommended_swaps, select_variant


def fake_game(job):
    bracket, variant, index = job
    return dict(outcome="loss", bracket=bracket, variant=variant["id"],
                access={n: dict(origin="normal", turn=2) for n in variant["added"]})


class BlockSamplingTests(unittest.TestCase):
    def test_size(self):
        self.assertEqual([recommended_swaps(n) for n in (0, 4, 12, 25, 45, 53, 90)],
                         [0, 2, 3, 5, 6, 8, 10])

    def test_selection(self):
        main = ["L1", "L2", "M1", "M2"]
        side = ["L3", "S1", "S2"]
        v = select_variant(main, side, 2, {"L3", "S1"}, random.Random(5),
                           lambda n: n.startswith("L"), 0)
        self.assertEqual(set(v["added"]), {"L3", "S1"})
        self.assertEqual(sum(n.startswith("L") for n in v["removed"]), 1)
        self.assertEqual(v, select_variant(main, side, 2, {"L3", "S1"}, random.Random(5),
                                          lambda n: n.startswith("L"), 0))

    def test_coverage_and_budget(self):
        with tempfile.TemporaryDirectory() as tmp:
            cfg = execute_blocks(Path(tmp) / "run", ["M1", "M2"], ["S1", "S2"],
                                 1, lambda _: False, fake_game, 1, {}, 1, 10,
                                 threshold=2, batch=2, max_games=20,
                                 drawn_target=3, t4_target=3)
            self.assertEqual(cfg["status"], "finished")
            self.assertFalse(cfg["remaining"])
            self.assertTrue(all(c["drawn"] >= 3 for c in cfg["observation_counts"].values()))
            self.assertTrue((Path(tmp) / "run" / "blocks.json").exists())
        with tempfile.TemporaryDirectory() as tmp:
            cfg = execute_blocks(Path(tmp) / "run", ["M"], ["S"], 1, lambda _: False,
                                 fake_game, 1, {}, 1, 10, max_games=1)
            self.assertEqual(cfg["status"], "incomplete")


if __name__ == "__main__":
    unittest.main()
