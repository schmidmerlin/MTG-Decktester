"""Synthetic unit tests only. No games or simulations."""
import sys
import unittest
from pathlib import Path
from types import SimpleNamespace

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "baseline_v06/engine"))
from board_context import BoardContext, observe_board, observe_removals


class Fake:
    def __init__(self):
        self.board = []
        self.life = 40
        self.turn = 1

    def addperm(self, name):
        p = dict(id=len(self.board)+1, n=name, turn=self.turn)
        self.board.append(p)
        return p


class Table:
    def __init__(self, game):
        self.g = game

    def remove(self, target, mode, cause, actor):
        self.g.board.remove(target.ref)
        return True


class BoardContextTests(unittest.TestCase):
    def test_scoped_snapshots_and_removal(self):
        events = []
        recorder = BoardContext("Commander", events.append)
        g = Fake()
        original = Fake.addperm
        with observe_board(Fake, recorder), observe_removals(Table, recorder):
            p = g.addperm("Commander")
            self.assertTrue(events[-1]["after"]["commander_present"])
            Table(g).remove(SimpleNamespace(ref=p), "destroy", "spell", 1)
        self.assertIs(Fake.addperm, original)
        self.assertEqual(events[-1]["event"], "remove")
        self.assertEqual(events[-1]["permanent_id"], 1)
        self.assertFalse(events[-1]["after"]["commander_present"])

    def test_restore_on_error(self):
        original = Fake.addperm
        with self.assertRaises(ValueError):
            with observe_board(Fake, BoardContext("Commander", lambda _: None)):
                raise ValueError()
        self.assertIs(Fake.addperm, original)


if __name__ == "__main__":
    unittest.main()
