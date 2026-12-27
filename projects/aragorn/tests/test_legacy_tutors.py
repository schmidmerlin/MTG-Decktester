import unittest
import run_accepted_exploratory as r
import sim


class LegacyTutorTests(unittest.TestCase):
    def exercise(self,name,check):
        four=r.base.engine.common.Four;original=four.__init__;seen=[]
        def setup(t,*args,**kwargs):
            original(t,*args,**kwargs);g=t.g
            if name in g.lib:g.lib.remove(name)
            if name not in g.hand:g.hand.append(name)
            from collections import Counter
            g.pool.extend('WURGCC');g.floats.extend(Counter() for _ in range(6))
            plan=g.payment(name)
            self.assertIsNotNone(plan)
            before=set(g.hand)-{name}
            g.cast(name,plan)
            check(g,before);seen.append(True)
        four.__init__=setup
        try:
            result=r.base.engine.task(('B4',dict(id=0,removed=[],added=[]),12022))
            self.assertNotEqual(result['outcome'],'error',result.get('error'))
            self.assertTrue(seen)
        finally:four.__init__=original

    def test_imperial(self):
        def check(g,before):
            new=set(g.hand)-before
            self.assertEqual(len(new),1)
            n=new.pop()
            self.assertTrue(sim.iscre(n))
            self.assertLessEqual(sim.power(n),2)
            self.assertEqual(g.logx['tutor']['Imperial Recruiter'],1)
        self.exercise('Imperial Recruiter',check)

    def test_gamble_discards(self):
        def check(g,before):
            self.assertEqual(g.logx['tutor']['Gamble'],1)
            self.assertEqual(len(g.hand),len(before))
            self.assertEqual(len(g.grave),1)
        self.exercise('Gamble',check)
