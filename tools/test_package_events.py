import sys
import unittest
from pathlib import Path
from types import SimpleNamespace

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "baseline_v06/engine"))
from package_events import PackageEvents, cast_contexts, observe_casts


class Pilot:
    def __init__(self):
        self.turn = 1
        self.board = []

    def effective_power(self, p):
        return 2

    def cast_triggers(self, n):
        pass


class Tests(unittest.TestCase):
    def test_replay_removal_and_return(self):
        p = Pilot()
        r = PackageEvents()
        with observe_casts(Pilot, r):
            p.cast_triggers("Bloom")
            p.board.append(dict(id=1, n="Bloom", turn=1, cre=True))
            p.turn = 2
            p.cast_triggers("Instant")
            p.board.clear()
            p.cast_triggers("Alarm")
            p.board.append(dict(id=1, n="Bloom", turn=2, cre=True))
            p.cast_triggers("Sorcery")
        contexts = list(cast_contexts(r.events))
        self.assertEqual([set(b) for _, b in contexts], [set(), {"Bloom"}, set(), {"Bloom"}])
        self.assertEqual([e["number"] for e, _ in contexts], [1, 2, 3, 4])
        self.assertEqual(contexts[1][0]["creatures"], 1)

    def test_tokens_aggregated(self):
        p = Pilot()
        p.board.append(dict(id=1, n="@human", token="human", cre=True))
        r = PackageEvents()
        r.cast(p, "Overrun")
        e, b = next(cast_contexts(r.events))
        self.assertEqual(e["creatures"], 1)
        self.assertEqual(b, frozenset())


if __name__ == "__main__":
    unittest.main()
