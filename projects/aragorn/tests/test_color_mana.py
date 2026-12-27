import unittest
from collections import Counter
import run_accepted_exploratory as r


class ColorManaTests(unittest.TestCase):
    def exercise(self,check):
        four=r.base.engine.common.Four;original=four.__init__;seen=[]
        def setup(t,*args,**kwargs):
            original(t,*args,**kwargs);check(t.g);seen.append(True)
        four.__init__=setup
        try:
            result=r.base.engine.task(('B4',dict(id=0,removed=[],added=[]),12040))
            self.assertNotEqual(result['outcome'],'error',result.get('error'))
            self.assertTrue(seen)
        finally:four.__init__=original

    def test_elder(self):
        def check(g):
            p=g.addperm('Faeburrow Elder');p['turn']=-1
            g.addperm('Faerie Mastermind')
            g.addperm('Birds of Paradise')
            self.assertEqual(g.effective_power(p),3)
            opts=next(z[1] for z in g.sources('Sol Ring') if z[0] is p)
            self.assertEqual(set(opts[0]),set('WUG'))
        self.exercise(check)

    def test_katilda(self):
        def check(g):
            p=g.addperm('Katilda, Dawnhart Prime');p['turn']=-1
            a=g.token();b=g.token()
            g.pool=list('CCCCGW');g.floats=[Counter() for _ in g.pool]
            self.assertTrue(g.extra_actions())
            self.assertTrue(p['tap'])
            self.assertEqual([q['counters'] for q in (p,a,b)],[1,1,1])
        self.exercise(check)
