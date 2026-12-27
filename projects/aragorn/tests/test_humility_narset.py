import unittest
import run_accepted_exploratory as r


class StaticTests(unittest.TestCase):
    def exercise(self,check):
        four=r.base.engine.common.Four;original=four.__init__;seen=[]
        def setup(t,*args,**kwargs):
            original(t,*args,**kwargs);check(t,t.g);seen.append(True)
        four.__init__=setup
        try:
            result=r.base.engine.task(('B4',dict(id=0,removed=[],added=[]),12044))
            self.assertNotEqual(result['outcome'],'error',result.get('error'))
            self.assertTrue(seen)
        finally:four.__init__=original

    def test_humility(self):
        def check(t,g):
            g.addperm('Humility')
            p=g.addperm('Birds of Paradise');p['turn']=-1
            self.assertEqual(g.effective_power(p),1)
            self.assertEqual(g.effective_toughness(p),1)
            self.assertFalse(any(z[0] is p for z in g.sources('Sol Ring')))
        self.exercise(check)

    def test_narset_loyalty(self):
        def check(t,g):
            p=g.addperm('Narset, Parter of Veils');p['loyalty']=5
            self.assertTrue(g.extra_actions())
            self.assertEqual(p['loyalty'],3)
        self.exercise(check)

    def test_narset_limits_extra_draws(self):
        def check(t,g):
            g.addperm('Narset, Parter of Veils')
            t.add(1,'engine')
            before=t.players[1].extra_draws
            t.start(1)
            self.assertEqual(t.players[1].extra_draws,before)
        self.exercise(check)
