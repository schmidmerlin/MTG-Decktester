import unittest
from .land_metrics import include_fetches


class LandMetricsTests(unittest.TestCase):
    def test_fetch_counts_in_all_three_and_deduplicates(self):
        base = dict(drawn=['Polluted Delta'], played=['Polluted Delta', 'Swamp'], t4=['Polluted Delta'])
        events = [
            dict(event='fetch', card='Polluted Delta', target='Swamp#1'),
            dict(event='land', card='Swamp#1', fetched=True, round=3, active=0),
            dict(event='land', card='Swamp#1', fetched=True, round=3, active=0),
        ]
        r = include_fetches(base, events, 0)
        self.assertEqual(r['drawn'], ['Polluted Delta', 'Swamp'])
        self.assertEqual(r['played'], ['Polluted Delta', 'Swamp'])
        self.assertEqual(r['t4'], ['Polluted Delta', 'Swamp'])
        self.assertEqual(r['drawn_natural'], ['Polluted Delta'])

    def test_fetch_source_is_played_even_without_land_event(self):
        base = dict(drawn=['Arid Mesa'], played=[], t4=['Arid Mesa'])
        events = [dict(event='fetch', card='Arid Mesa', target='Plains#2'),
                  dict(event='land', card='Plains#2', fetched=True, round=2, active=0)]
        r = include_fetches(base, events, 0)
        self.assertEqual(r['played'], ['Arid Mesa', 'Plains'])
        self.assertEqual(r['fetch_sources'], ['Arid Mesa'])
        self.assertEqual(r['t4'], ['Arid Mesa', 'Plains'])

    def test_real_pilot_fetch_source_and_target(self):
        from .mana_matrix_tests import fixture, land
        t = fixture('Arid Mesa')
        land(t, 'Arid Mesa')
        events = t.log
        target = t.name(t.lands()[0])
        r = include_fetches(dict(drawn=['Arid Mesa'], played=[], t4=['Arid Mesa']), events, 0)
        self.assertIn('Arid Mesa', r['played'])
        self.assertIn(target, r['drawn'])
        self.assertIn(target, r['played'])
        self.assertIn(target, r['t4'])

    def test_t4_cutoff_and_failed_fetch(self):
        events = [
            dict(event='fetch', card='Fetch', target='Never entered#1'),
            dict(event='land', card='Plains#1', fetched=True, round=4, active=2),
            dict(event='land', card='Mountain#1', fetched=True, round=5, active=0),
            dict(event='land', card='Swamp#1', fetched=False, round=2, active=0),
        ]
        r = include_fetches(dict(drawn=[], played=[], t4=[]), events, 0)
        self.assertEqual(r['drawn'], ['Mountain', 'Plains'])
        self.assertEqual(r['played'], ['Mountain', 'Plains'])
        self.assertEqual(r['t4'], [])

    def test_fetch_on_own_fourth_turn_is_early(self):
        e = dict(event='land', card='Plains#1', fetched=True, round=4, active=0)
        self.assertEqual(include_fetches({}, [e], 0)['t4'], ['Plains'])


if __name__ == '__main__':
    unittest.main()
