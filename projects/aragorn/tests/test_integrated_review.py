import csv,json,unittest
from pathlib import Path

ROOT=Path(__file__).resolve().parents[3]
PROJECT=ROOT/'projects/aragorn'

class IntegratedReviewTests(unittest.TestCase):
    def setUp(self):
        self.review=json.loads((PROJECT/'qualitative_review_b4.json').read_text())
        with (PROJECT.parents[1]/'archive/aragorn/results/2026-12-27-b4-block2-full/cards.csv').open() as f:
            self.cards={r['card']:r for r in csv.DictReader(f) if r['origin']!='Commander'}
    def test_complete(self):
        self.assertEqual(len(self.review),len(self.cards))
        self.assertEqual({r['card'] for r in self.review},set(self.cards))
    def test_reasons_and_tags(self):
        for r in self.review:
            self.assertIn(r['tag'],('Strong','Uncertain','Weak'))
            self.assertTrue(r['reason'].strip())
    def test_metrics_match_cohort(self):
        for r in self.review:
            source=self.cards[r['card']]
            for m in ('drawn','played','t4'):
                self.assertEqual(r['metrics'][m]['n'],int(source[m+'_n']))
                wr=float(source[m+'_wr']) if source[m+'_wr'] else None
                self.assertEqual(r['metrics'][m]['wr'],wr)

if __name__=='__main__':unittest.main()
