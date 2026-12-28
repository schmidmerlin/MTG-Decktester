import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "baseline_v06/engine"))
sys.path.insert(0, str(Path(__file__).resolve().parent))
from package_context import PackageContext, observe_packages
from package_analysis import analyse


class Pilot:
    def __init__(self):
        self.turn = 1
        self.board = []
        self.next_id = 0

    def addperm(self, n):
        self.next_id += 1
        p = dict(id=self.next_id, n=n, turn=self.turn, cre=True)
        self.board.append(p)
        return p

    def enter_cre(self, p):
        pass

    def cast_triggers(self, n):
        pass

    def cast(self, n):
        self.cast_triggers(n)
        if n == "Instant":
            return
        p = self.addperm(n)
        self.enter_cre(p)


class PackageTests(unittest.TestCase):
    def test_board_is_before_spell_and_preserves_entry_turn(self):
        p = Pilot()
        rec = PackageContext("Commander")
        original = Pilot.cast
        with observe_packages(Pilot, rec):
            p.cast("Commander")
            p.turn = 3
            p.cast("Instant")
            p.cast("Creature")
        self.assertIs(Pilot.cast, original)
        casts = [e for e in rec.events if e["event"] == "spell_cast"]
        self.assertEqual(casts[0]["board"], [])
        self.assertEqual([p["name"] for p in casts[1]["board"]], ["Commander"])
        self.assertEqual(casts[1]["board"][0]["entered_turn"], 1)
        self.assertEqual(casts[1]["board"][0]["age_turns"], 2)
        entries = [e for e in rec.events if e["event"] == "permanent_entered"]
        self.assertEqual(len(entries), 2)
        self.assertEqual(entries[0]["cast_turn"], 1)
        self.assertEqual(entries[1]["cast_turn"], 3)

    def test_first_cast_and_duplicate_game(self):
        p = Pilot()
        rec = PackageContext("Commander")
        with observe_packages(Pilot, rec):
            p.cast("Commander")
            p.turn = 2
            p.cast("Instant")
            p.cast("Instant")
        row = rec.result(1, "B4", "win")
        rows = analyse([row])
        pair = next(r for r in rows if r["card"] == "Instant" and r["permanent"] == "Commander")
        self.assertEqual(pair["present_n"], 1)
        self.assertEqual(pair["earlier_turn"], 1)
        with self.assertRaises(ValueError):
            analyse([row, row])

    def test_restore_after_error(self):
        original = Pilot.cast
        with self.assertRaises(RuntimeError):
            with observe_packages(Pilot, PackageContext("Commander")):
                raise RuntimeError()
        self.assertIs(Pilot.cast, original)


if __name__ == "__main__":
    unittest.main()
