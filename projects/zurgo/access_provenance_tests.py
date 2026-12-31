"""Regression tests for Zurgo access provenance."""
import unittest
from .run_b3_presence import summarize


def summary(events):
    return summarize(dict(events=events, seat=0, outcome='win', round=5))


class AccessProvenanceTests(unittest.TestCase):
    def test_direct_tutor_search_after_receive(self):
        r = summary([
            dict(event='access', card='Blood Artist#1', source='Diabolic Intent', round=2),
            dict(event='search', card='Blood Artist#1', source='Diabolic Intent'),
        ])
        self.assertEqual(r['tutored'], ['Blood Artist'])
        self.assertEqual(r['drawn'], [])
        self.assertEqual(r['t4'], [])
        self.assertEqual(r['tutor_access'][0]['source'], 'Diabolic Intent')

    def test_topdeck_counts_only_when_received(self):
        search = dict(event='search', card='Blood Artist#1', source='Vampiric Tutor')
        self.assertEqual(summary([search])['tutored'], [])
        r = summary([search, dict(event='access', card='Blood Artist#1', source='turn', round=2)])
        self.assertEqual(r['tutored'], ['Blood Artist'])
        self.assertEqual(r['drawn'], [])
        self.assertEqual(r['tutor_access'][0]['mode'], 'topdeck')

    def test_natural_draw_and_play_remain_separate(self):
        r = summary([dict(event='access', card='Blood Artist#1', source='turn', round=2),
                     dict(event='cast', card='Blood Artist#1')])
        self.assertEqual(r['drawn'], ['Blood Artist'])
        self.assertEqual(r['played'], ['Blood Artist'])
        self.assertEqual(r['tutored'], [])


if __name__ == '__main__':
    unittest.main()
