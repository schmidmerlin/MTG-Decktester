import unittest
from collections import Counter
import run_accepted_exploratory as r


class EquipmentTests(unittest.TestCase):
    def exercise(self,check):
        four=r.base.engine.common.Four;original=four.__init__;seen=[]
        def setup(t,*args,**kwargs):
            original(t,*args,**kwargs);check(t,t.g);seen.append(True)
        four.__init__=setup
        try:
            result=r.base.engine.task(('B4',dict(id=0,removed=[],added=[]),12035))
            self.assertNotEqual(result['outcome'],'error',result.get('error'))
            self.assertTrue(seen)
        finally:four.__init__=original

    def test_clamp_token_dies_and_draws(self):
        def check(t,g):
            g.addperm('Skullclamp');p=g.token()
            calls=[];g.draw=lambda k=1,source=None:calls.append((k,source))
            g.pool=['C'];g.floats=[Counter()]
            self.assertTrue(g.extra_actions())
            self.assertNotIn(p,g.board)
            self.assertEqual(calls,[(2,'Skullclamp')])
        self.exercise(check)

    def test_clamp_persists_on_creature(self):
        def check(t,g):
            g.addperm('Skullclamp')
            p=g.addperm('Adeline, Resplendent Cathar')
            calls=[];g.draw=lambda k=1,source=None:calls.append((k,source))
            g.pool=['C'];g.floats=[Counter()]
            self.assertTrue(g.extra_actions())
            self.assertIn(p,g.board)
            self.assertEqual(g.clamp_id,p['id'])
            self.assertEqual(g.effective_power(p),2)
            t.mirror();x=next(x for x in t.pieces(0) if x.ref is p)
            t.remove(x,'destroy','test',1)
            self.assertEqual(calls,[(2,'Skullclamp')])
        self.exercise(check)

    def test_greaves_haste_and_shroud(self):
        def check(t,g):
            g.addperm('Lightning Greaves')
            p=g.addperm('Adeline, Resplendent Cathar')
            g.extra_actions()
            self.assertTrue(g.ready(p));self.assertTrue(g.shroud(p))
        self.exercise(check)
