import json
import unittest

from .analysis_logging import AnalysisLog
from .run_analysis_logging import AnalysisB3, AnalysisB4, play
from .sideboard_rules import SideboardB3, SideboardB4
from .playable_adapter import b3, b4, run_table
from .review_adapter import submitted
from .sideboard_preflight import load_pool


def run_table_for(cls, bracket, seed, analysis=False):
    data, zones = submitted()
    _, _, _, extra = load_pool()
    data.update(extra)
    if bracket == 'B3':
        cfg = b3.calibrated()
        pod = b3.sample_profiles(seed, cfg)[1:]
    else:
        cfg = b4.High.default_config()
        pod = [b4.plan(seed, i)['kind'] for i in range(3)]
    cfg.limit = 30
    kw = dict(analysis_cards=['Pitiless Plunderer'], trigger_event='attack') if analysis else {}
    t = cls(['pilot', *pod], seed, cfg, **kw)
    if bracket == 'B4':
        t.setup()
    t.prepare_sideboard(data, zones['Commander'] + zones['Maindeck'])
    result = run_table(t, bracket, 0, cfg.limit, fixture='test')
    return t, result


class AnalysisLoggingTests(unittest.TestCase):
    def test_trigger_preserves_prior_context_and_all_later_events(self):
        log = AnalysisLog(['Pitiless Plunderer'])
        kw = dict(rnd=1, turn=1, active=0, phase='main')
        log.record('analysis_main_choice', {'selected': 'other'}, **kw)
        log.record('access', {'card': 'Pitiless Plunderer#1'}, **kw)
        log.record('unusual_event', {'source': 9}, piece_names={9: 'Other card'}, **kw)
        self.assertEqual([r['detail'] for r in log.rows], ['context', 'full', 'full'])
        self.assertEqual(log.rows[-1]['data']['source_name'], 'Other card')
        self.assertEqual(log.trigger['event'], 'access')
        json.dumps(log.export())

    def test_event_trigger_and_no_trigger(self):
        log = AnalysisLog(['Pitiless Plunderer'], 'loss')
        kw = dict(rnd=1, turn=1, active=0, phase='combat')
        log.record('attack', {}, **kw)
        self.assertFalse(log.triggered)
        log.record('loss', {'id': 12}, **kw)
        self.assertTrue(log.triggered)
        self.assertEqual(log.trigger['event'], 'loss')

    def test_observer_does_not_change_game_path(self):
        for bracket, normal, observed in [('B3', SideboardB3, AnalysisB3),
                                          ('B4', SideboardB4, AnalysisB4)]:
            with self.subTest(bracket=bracket):
                _, base = run_table_for(normal, bracket, 540009)
                t, result = run_table_for(observed, bracket, 540009, True)
                self.assertEqual(base, result)
                rows = t.analysis_log.rows
                self.assertTrue(t.analysis_log.triggered)
                self.assertTrue(any(r['event'] == 'analysis_main_choice' and
                                    'context' in r['data'] for r in rows))
                self.assertTrue(any(r['event'] == 'analysis_trigger_order' for r in rows))
                self.assertTrue(any(r['event'] == 'analysis_attack_choice' for r in rows))
                json.dumps(t.analysis_log.export())

    def test_untriggered_game_is_retained(self):
        row = play('B3', 540000, 0, ['Pitiless Plunderer'])
        self.assertFalse(row['analysis']['triggered'])
        self.assertEqual(row['analysis']['events'], [])
        self.assertIn(row['outcome'], ('win', 'loss', 'draw', 'limit'))


if __name__ == '__main__':
    unittest.main()
