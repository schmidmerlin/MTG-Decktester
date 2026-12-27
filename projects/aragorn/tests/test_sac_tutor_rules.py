import unittest
from types import SimpleNamespace
import run_accepted_exploratory as r
import sim
import sac_tutor_rules as rules

class SacTutorTests(unittest.TestCase):
    def test_exact_and_maximum(self):
        g=SimpleNamespace(lib=['Birds of Paradise','Adeline, Resplendent Cathar',
                               'Chulane, Teller of Tales'])
        exact=rules.targets(g,'Neoform',2)
        maximum=rules.targets(g,'Eldritch Evolution',2)
        self.assertEqual(exact,['Adeline, Resplendent Cathar'])
        self.assertEqual(set(maximum),{'Birds of Paradise','Adeline, Resplendent Cathar'})
        self.assertEqual(rules.creature_value({'token':True}),0)
    def exercise(self,target):
        four=r.base.engine.common.Four
        original=four.__init__
        observed={}
        def setup(table,*args,**kwargs):
            original(table,*args,**kwargs)
            g=table.g
            if target in g.lib:g.lib.remove(target);g.hand.append(target)
            for n in [n for n in g.lib if sim.land(n) and n not in sim.FETCH][:9]:
                g.lib.remove(n);g.playland(n)
            q=g.token()
            before=len(g.creatures())
            plan=g.payment(target)
            self.assertIsNotNone(plan)
            g.cast(target,plan)
            observed.update(sacrificed=q not in g.board, before=before,
                            after=len(g.creatures()))
        four.__init__=setup
        try:
            old=next(n for n in r.base.engine.original_main if not sim.landopt(n))
            result=r.base.engine.task(('B4',dict(id=0,removed=[old],added=[target]),12000))
            self.assertNotEqual(result['outcome'],'error',result.get('error'))
            self.assertTrue(observed['sacrificed'])
        finally:
            four.__init__=original
    def test_neoform_integration(self):self.exercise('Neoform')
    def test_evolution_integration(self):self.exercise('Eldritch Evolution')
