import unittest
import run_accepted_exploratory as r
import sim


class FinaleTests(unittest.TestCase):
    def exercise(self,x,from_grave):
        four=r.base.engine.common.Four;original=four.__init__;seen={}
        def setup(t,*args,**kwargs):
            original(t,*args,**kwargs);g=t.g
            target='Adeline, Resplendent Cathar'
            if target in g.hand:g.hand.remove(target)
            if target in g.lib:g.lib.remove(target)
            if from_grave:g.grave.append(target)
            else:g.lib.append(target)
            if 'Finale of Devastation' in g.lib:g.lib.remove('Finale of Devastation')
            if 'Finale of Devastation' not in g.hand:g.hand.append('Finale of Devastation')
            from collections import Counter
            mana='G'*(x+2)
            g.pool.extend(mana);g.floats.extend(Counter() for _ in mana)
            held=[n for n in g.lib if sim.iscre(n) and sim.mv(n)<=x and n!=target]
            for n in held:g.lib.remove(n)
            plan=g.payment('Finale of Devastation',x)
            self.assertIsNotNone(plan)
            g.planned_x={'Finale of Devastation':x}
            g.cast('Finale of Devastation',plan)
            g.lib.extend(held)
            p=g.permanents(target)[0]
            seen.update(buff=p['buff'],haste=p.get('haste',False),grave=list(g.grave))
        four.__init__=setup
        try:
            result=r.base.engine.task(('B4',dict(id=0,removed=[],added=[]),12020))
            self.assertNotEqual(result['outcome'],'error',result.get('error'))
            self.assertEqual(seen['buff'],x if x>=10 else 0)
            self.assertEqual(seen['haste'],x>=10)
            self.assertNotIn('Adeline, Resplendent Cathar',seen['grave'])
        finally:four.__init__=original

    def test_grave_small(self):self.exercise(3,True)
    def test_library_large(self):self.exercise(10,False)
