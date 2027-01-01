import unittest
from projects.sarkhan.report import aggregate


class ReportTest(unittest.TestCase):
    def test_provenance_and_limits(self):
        events = [
            {"event": "access", "card": "Island", "source_kind": "fetch", "own_turn": 3},
            {"event": "tutor_draw", "card": "Goldspan Dragon", "own_turn": 2},
            {"event": "cast", "card": "Goldspan Dragon"},
            {"event": "tutor_board", "card": "Ganax, Astral Hunter"},
            {"event": "access", "card": "Sarkhan, Soul Aflame", "source_kind": "natural", "own_turn": 1},
        ]
        rows, outcomes = aggregate([{"outcome": "win", "events": events},
                                    {"outcome": "limit", "events": events}])
        cards = {r["card"]: r for r in rows}
        self.assertEqual(cards["Island"]["t4_n"], 1)
        self.assertEqual(cards["Goldspan Dragon"]["drawn_n"], 0)
        self.assertEqual(cards["Goldspan Dragon"]["tutored_n"], 1)
        self.assertEqual(cards["Goldspan Dragon"]["played_n"], 1)
        self.assertEqual(cards["Ganax, Astral Hunter"]["played_n"], 1)
        self.assertEqual(cards["Sarkhan, Soul Aflame"]["drawn_n"], 0)
        self.assertEqual(cards["Island"]["overall_n"], 1)
        self.assertEqual(outcomes["limit"], 1)
