import unittest
from unittest.mock import patch
from run_combined_exploratory import (
    engine, is_land, pending_cards, pool_names, sample_variants
)


class CombinedExploratoryTests(unittest.TestCase):
    def test_full_pool_and_land_count(self):
        pool = pool_names()
        main = engine.original_main
        self.assertEqual(len(pool), 56)
        self.assertFalse(set(main) & set(pool))
        variants = list(sample_variants(main, pool, 8, 120, 20261227))
        seen = set()
        for v in variants:
            deck = (set(main) - set(v["removed"])) | set(v["added"])
            self.assertEqual(len(deck), 99)
            self.assertEqual(sum(map(is_land, deck)), sum(map(is_land, main)))
            self.assertEqual(len(v["added"]), 8)
            seen.update(v["added"])
        self.assertEqual(seen, set(pool))

    def test_reproducible(self):
        args = (engine.original_main, pool_names(), 8, 10, 123)
        self.assertEqual(list(sample_variants(*args)), list(sample_variants(*args)))

    def test_pending_blocks_simulation(self):
        from run_combined_exploratory import main
        import tempfile
        from pathlib import Path
        import sys
        import run_combined_exploratory as runner
        sys.path.insert(0,str(runner.ROOT/'tools'))
        with tempfile.TemporaryDirectory() as temp:
            out=Path(temp)/'output'
            with patch("pool_readiness.check_pool",return_value={"ready":False,"missing":["Missing"]}), \
                 patch("sys.argv", ["runner", "--out", str(out)]):
                with self.assertRaises(SystemExit) as exc:
                    main()
                self.assertEqual(exc.exception.code, 2)
                self.assertFalse(out.exists())

    def test_invalid_inputs(self):
        with self.assertRaises(ValueError):
            list(sample_variants(["a"], ["a"], 1, 1, 1, lambda _: False))
        with self.assertRaises(ValueError):
            list(sample_variants(["a"], ["b"], 1, 1, 1, lambda x: x == "a"))


if __name__ == "__main__":
    unittest.main()
