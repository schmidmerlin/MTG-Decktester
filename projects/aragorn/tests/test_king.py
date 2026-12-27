import unittest
from collections import Counter
import run_accepted_exploratory as r


class KingTests(unittest.TestCase):
    def exercise(self,check):
        four=r.base.engine.common.Four;original=four.__init__;seen=[]
        def setup(t,*args,**kwargs):
            original(t,*args,**kwargs);t.active=0
            check(t.g);seen.append(True)
        four.__init__=setup
        try:
            result=r.base.engine.task(('B4',dict(id=0,removed=[],added=[]),12038))
            self.assertNotEqual(result['outcome'],'error',result.get('error'))
            self.assertTrue(seen)
        finally:four.__init__=original

    def test_second_draw_after_king_enters(self):
        def check(g):
            g.draw();g.addperm("King T'Challa")
            before=len(g.lib);g.draw()
            self.assertEqual(before-len(g.lib),2)
        self.exercise(check)

    def test_transform(self):
        def check(g):
            p=g.addperm("King T'Challa")
            g.hand=[];g.combat_done=False
            g.pool.extend('WWUUCCCC');g.floats.extend(Counter() for _ in range(8))
            self.assertTrue(g.extra_actions())
            self.assertTrue(p['king_transformed'])
            self.assertEqual((p['p'],p['t']),(3,3))
        self.exercise(check)
