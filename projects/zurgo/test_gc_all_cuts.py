"""Non-simulation tests for the individual GC screen and paired analysis."""
import unittest
from .run_gc_all_cuts import GCS, SCREEN, CONFIRM, jobs_for, paired, metric, order


class TestGcAllCuts(unittest.TestCase):
    def test_schedule(self):
        jobs=list(jobs_for(['A','B']))
        self.assertEqual(len(jobs),SCREEN+CONFIRM+len(GCS)*2*SCREEN)
        self.assertEqual(len(set(jobs)),len(jobs))
        for g in GCS:
            self.assertEqual(sum(p=='screen' and n==g for p,n,c,i in jobs),2*SCREEN)

    def test_paired_excludes_limits(self):
        rows=[dict(index=0,outcome='win'),dict(index=1,outcome='loss'),
              dict(index=2,outcome='limit')]
        ref={0:dict(outcome='loss'),1:dict(outcome='win'),2:dict(outcome='win')}
        result=paired(rows,ref)
        self.assertEqual(result['paired_n'],2)
        self.assertEqual(result['delta_pp'],0)
        self.assertGreater(result['high_pp'],0)

    def test_card_metric_is_conditional(self):
        rows=[dict(outcome='win',drawn=['A']),dict(outcome='loss',drawn=['B']),
              dict(outcome='limit',drawn=['A'])]
        self.assertEqual(metric(rows,'A','drawn')['drawn_n'],1)
        self.assertIsNone(metric(rows,'C','drawn')['drawn_wr'])

    def test_rank_prefers_paired_delta(self):
        a=dict(delta_pp=2,in_drawn_n=1,in_drawn_wins=0,cut='A')
        b=dict(delta_pp=1,in_drawn_n=1,in_drawn_wins=1,cut='B')
        self.assertGreater(order(a),order(b))


if __name__=='__main__':
    unittest.main()
