import tempfile
import unittest
from pathlib import Path
from simulation_fingerprint import model_fingerprint, run_fingerprint


class FingerprintTests(unittest.TestCase):
    def test_policy_rules_data_and_settings_change_identity(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            for name in ("baseline_v06/engine/rule.py", "baseline_v06/Lab/model.py",
                         "tools/metric.py", "projects/demo/deck.txt",
                         "projects/demo/tests/adapter.py", "projects/demo/policy.py"):
                p = root / name
                p.parent.mkdir(parents=True, exist_ok=True)
                p.write_text("original")
            def fingerprint(bracket="B4", setting=1):
                return model_fingerprint(root, "demo", "projects/demo/policy.py",
                                         bracket, {"setting": setting})["model_sha256"]
            initial = fingerprint()
            self.assertEqual(initial, fingerprint())
            for name in ("baseline_v06/engine/rule.py", "projects/demo/policy.py",
                         "projects/demo/tests/adapter.py", "projects/demo/deck.txt"):
                p = root / name
                p.write_text("changed")
                self.assertNotEqual(initial, fingerprint(), name)
                p.write_text("original")
            self.assertNotEqual(initial, fingerprint("B3"))
            self.assertNotEqual(initial, fingerprint(setting=2))
            self.assertNotEqual(run_fingerprint(initial, {}, {"start": 1}, {}),
                                run_fingerprint(initial, {}, {"start": 2}, {}))


if __name__ == "__main__":
    unittest.main()
