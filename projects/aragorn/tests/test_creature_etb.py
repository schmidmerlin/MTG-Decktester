import unittest
from collections import Counter
import run_accepted_exploratory as r


class CreatureEtbTests(unittest.TestCase):
    def exercise(self,check):
        four=r.base.engine.common.Four;original=four.__init__;seen=[]
        def setup(t,*args,**kwargs):
            original(t,*args,**kwargs);check(t,t.g);seen.append(True)
        four.__init__=setup
        try:
            result=r.base.engine.task(('B4',dict(id=0,removed=[],added=[]),12041))
            self.assertNotEqual(result['outcome'],'error',result.get('error'))
            self.assertTrue(seen)
        finally:four.__init__=original

    def test_loran_destroy_and_draw(self):
        def check(t,g):
            x=t.add(1,'gear')
            p=g.addperm('Loran of the Third Path');p['turn']=-1
            g.enter_cre(p)
            self.assertIsNone(t.owner(x))
            calls=[];g.draw=lambda k=1,source=None:calls.append(source)
            self.assertTrue(g.extra_actions())
            self.assertTrue(p['tap'])
            self.assertEqual(calls,['Loran of the Third Path'])
        self.exercise(check)

    def test_rocco_only_when_cast(self):
        def check(t,g):
            n='Rocco, Cabaretti Caterer'
            p=g.addperm(n);g.lastSpell=None
            before=len(g.lib);g.enter_cre(p)
            self.assertEqual(len(g.lib),before)
            g.board.remove(p)
            if n in g.lib:g.lib.remove(n)
            g.hand=[n];g.pool=list('CCCRGW');g.floats=[Counter() for _ in g.pool]
            g.planned_x={n:2}
            plan=g.payment(n,2);self.assertIsNotNone(plan)
            g.cast(n,plan)
            self.assertLess(len(g.lib),before)
        self.exercise(check)
