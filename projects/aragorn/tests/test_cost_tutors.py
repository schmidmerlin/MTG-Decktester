import unittest
import run_accepted_exploratory as r
import sim


class CostTutorTests(unittest.TestCase):
    def exercise(self,name):
        four=r.base.engine.common.Four;original=four.__init__;seen={}
        def setup(t,*args,**kwargs):
            original(t,*args,**kwargs);g=t.g
            if name in g.lib:g.lib.remove(name)
            if name not in g.hand:g.hand.append(name)
            if name=='Natural Order':
                sac=g.token('twotone')
            else:
                land=next(n for n in g.lib if sim.land(n) and n not in sim.FETCH)
                g.lib.remove(land);g.playland(land)
                sac=g.permanents(land)[0]
            from collections import Counter
            g.pool.extend('GGGG');g.floats.extend(Counter() for _ in range(4))
            before=len(g.board)
            plan=g.payment(name)
            self.assertIsNotNone(plan)
            g.cast(name,plan)
            seen['removed']=sac not in g.board
            seen['replacement']=len(g.board)==before
        four.__init__=setup
        try:
            result=r.base.engine.task(('B4',dict(id=0,removed=[],added=[]),12021))
            self.assertNotEqual(result['outcome'],'error',result.get('error'))
            self.assertTrue(seen['removed'])
            self.assertTrue(seen['replacement'])
        finally:four.__init__=original
    def test_natural_order(self):self.exercise('Natural Order')
    def test_crop_rotation(self):self.exercise('Crop Rotation')
