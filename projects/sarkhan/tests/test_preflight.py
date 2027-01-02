import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from projects.sarkhan import preflight


class PreflightTest(unittest.TestCase):
    def test_missing_independent_model_cannot_be_approved(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "oracle.json").write_text(json.dumps({"Example": {}}))
            (root / "testboard.txt").write_text("")
            (root / "baseline.txt").write_text("")
            (root / "current_validation.json").write_text('{"cards": {}}')
            (root / "pilot_validation.json").write_text(json.dumps({
                "cards": {"Example": {"tests": ["test_example.Case.test_path"],
                                      "game_path": "reviewed", "approved": True}},
                "full_deck_game_path": "diagnostic",
                "steel_model": {"verified": False}
            }))
            with patch.object(preflight, "HERE", root), patch.object(
                    preflight, "audit", return_value={"errors": [], "cards": 100}), patch.object(
                    preflight, "resolve_test", return_value=True):
                result = preflight.check()
            self.assertFalse(result["ready"])
            self.assertTrue(any("Steel Hellkite" in error for error in result["errors"]))

    def test_real_test_references_resolve(self):
        self.assertIsNotNone(preflight.resolve_test(
            "test_battle.BattleTest.test_player_lethal_preferred"))
        self.assertIsNone(preflight.resolve_test("test_battle.BattleTest.missing"))
