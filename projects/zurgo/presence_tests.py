"""Deterministic tests for presence sampling and metric windows."""
import unittest
from collections import Counter
from .run_b3_presence import select, summarize


class PresenceTests(unittest.TestCase):
    def test_fourth_own_turn_window_by_seat(self):
        events = [dict(event='access', card=str(i)+'#1', source='spell',
                       round=4, active=i) for i in range(4)]
        r = summarize(dict(events=events, seat=1, outcome='win'))
        # Seat 1 plays in position 1: active 3 precedes us, active 1 and 2 follow.
        self.assertEqual(r['t4'], ['0', '3'])
        self.assertEqual(r['drawn'], ['0', '1', '2', '3'])

    def test_tutor_and_play_are_separate(self):
        r = summarize(dict(seat=0, outcome='win', events=[
            dict(event='search', card='A#1', source='Vampiric Tutor'),
            dict(event='access', card='A#1', source='turn', round=2, active=0),
            dict(event='cast', card='A#1')]))
        self.assertEqual(r['drawn'], [])
        self.assertEqual(r['tutored'], ['A'])
        self.assertEqual(r['played'], ['A'])

    def test_sampling_unique_and_reproducible(self):
        m, b = [str(i) for i in range(12)], [str(i) for i in range(12,24)]
        c = {n:Counter() for n in m+b}
        v = select(m,b,c,3)
        self.assertEqual(v, select(m,b,c,3))
        self.assertEqual(len(set(v['in'])), 6)
        self.assertEqual(len(set(v['out'])), 6)
