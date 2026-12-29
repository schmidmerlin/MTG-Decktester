import tempfile
import unittest
from pathlib import Path

from deck_project import ROOT, load_adapter, read_deck


class DeckProjectTests(unittest.TestCase):
    def test_reference_deck_matches_pilot(self):
        zones = read_deck(ROOT / "projects/aragorn/deck.txt")
        result = load_adapter(ROOT, "aragorn").prepare(ROOT, zones)
        self.assertTrue(result["ready"])

    def test_reference_rejects_different_commander(self):
        zones = read_deck(ROOT / "projects/aragorn/deck.txt")
        zones["Commander"] = ["Different commander"]
        self.assertFalse(load_adapter(ROOT, "aragorn").prepare(ROOT, zones)["ready"])

    def test_empty_shell_cannot_run(self):
        with self.assertRaises(ValueError):
            read_deck(ROOT / "templates/deck_project/deck.txt")

    def test_duplicate_zone_rejected(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "deck.txt"
            path.write_text("[Commander]\n[Commander]\n", encoding="utf8")
            with self.assertRaisesRegex(ValueError, "repeated"):
                read_deck(path)

    def test_invalid_deck_id_rejected(self):
        with self.assertRaises(ValueError):
            load_adapter(ROOT, "../aragorn")


if __name__ == "__main__":
    unittest.main()
