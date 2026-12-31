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
        self.assertEqual(r['drawn_natural'], [])
        self.assertEqual(r['tutor_access'][0]['source'], 'Diabolic Intent')

    def test_topdeck_counts_only_when_received(self):
        search = dict(event='search', card='Blood Artist#1', source='Vampiric Tutor')
        self.assertEqual(summary([search])['tutored'], [])
        r = summary([search, dict(event='access', card='Blood Artist#1', source='turn', round=2)])
        self.assertEqual(r['tutored'], ['Blood Artist'])
        self.assertEqual(r['drawn'], [])
        self.assertEqual(r['t4'], [])
        self.assertEqual(r['tutor_access'][0]['mode'], 'topdeck')

    def test_tutor_to_board_counts_only_as_played(self):
        r = summary([dict(event='search', card='Blood Artist#1', source='Board tutor'),
                     dict(event='tutor_to_board', card='Blood Artist#1',
                          source='Board tutor', round=2)])
        self.assertEqual(r['played'], ['Blood Artist'])
        self.assertEqual(r['drawn'], [])
        self.assertEqual(r['t4'], [])
        self.assertEqual(r['tutored'], [])
        self.assertEqual(r['tutor_board_access'][0]['source'], 'Board tutor')

    def test_fetch_target_counts_as_draw_and_play(self):
        r = summary([dict(event='fetch', card='Arid Mesa', target='Plains#1'),
                     dict(event='land', card='Plains#1', fetched=True, round=2, active=0)])
        self.assertEqual(r['drawn'], ['Plains'])
        self.assertEqual(r['played'], ['Arid Mesa', 'Plains'])
        self.assertEqual(r['t4'], ['Plains'])
        self.assertEqual(r['tutored'], [])

    def test_late_tutor_and_duplicate_draw_do_not_inflate_counts(self):
        r = summary([dict(event='access', card='Blood Artist#1', source='turn', round=2),
                     dict(event='access', card='Blood Artist#1', source='Demonic Tutor', round=5)])
        self.assertEqual(r['drawn'], ['Blood Artist'])
        self.assertEqual(r['t4'], ['Blood Artist'])
        self.assertEqual(r['tutored'], ['Blood Artist'])

    def test_natural_draw_and_play_remain_separate(self):
        r = summary([dict(event='access', card='Blood Artist#1', source='turn', round=2),
                     dict(event='cast', card='Blood Artist#1')])
        self.assertEqual(r['drawn'], ['Blood Artist'])
        self.assertEqual(r['played'], ['Blood Artist'])
        self.assertEqual(r['tutored'], [])


if __name__ == '__main__':
    unittest.main()
