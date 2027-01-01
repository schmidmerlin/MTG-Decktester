import sys
import unittest
from pathlib import Path
ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "baseline_v06/Lab"))
from core import Table
from projects.sarkhan.game_rules import SarkhanEvents
from projects.sarkhan.rules import COMMANDER


class Host(SarkhanEvents, Table):
    allowed = ("aggro",)

    def __init__(self):
        super().__init__(["pilot", "aggro", "aggro", "aggro"])
        self.labels = {}
        self.treasures = 0
        self.damage_events = []
        self.init_sarkhan_events()

    def permanent(self, name, power=2, tough=2, dragon=False):
        p = self.add(0, "unit", power, tough)
        self.labels[p.uid] = name
        p.subtypes = frozenset({"Dragon"} if dragon else ())
        if dragon:
            self.dragon_entered(p)
        return p

    def make_treasure(self):
        self.treasures += 1

    def dragon_damage(self, source, amount):
        self.damage_events.append((source.uid, amount))


class EventsTest(unittest.TestCase):
    def test_copy_does_not_retrigger_entry(self):
        h = Host()
        s = h.permanent(COMMANDER)
        h.permanent("Ganax, Astral Hunter", 3, 4, True)
        h.resolve_dragon_events()
        self.assertEqual(h.treasures, 1)
        self.assertEqual((s.power, s.tough), (3, 4))
        h.cleanup_sarkhan()
        self.assertEqual((s.power, s.tough), (2, 2))
        self.assertEqual(h.treasures, 1)

    def test_non_dragon_does_not_trigger(self):
        h = Host()
        h.permanent(COMMANDER)
        h.permanent("Other", dragon=False)
        self.assertEqual(h.dragon_pending, [])

    def test_dragon_count_at_resolution(self):
        h = Host()
        h.permanent("Scourge of Valkas", 4, 4, True)
        h.resolve_dragon_events()
        h.permanent("Other Dragon", 5, 5, True)
        h.resolve_dragon_events()
        self.assertEqual([n for _, n in h.damage_events], [1, 2])


if __name__ == "__main__":
    unittest.main()
