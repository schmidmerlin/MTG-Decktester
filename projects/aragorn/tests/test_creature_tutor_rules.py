import random
import unittest
from collections import defaultdict, Counter
from types import SimpleNamespace
import run_accepted_exploratory
from creature_tutor_rules import search_to_hand, return_from_grave, spellseeker_eligible

def fixture():
    calls=[]
    return SimpleNamespace(lib=['Arcane Denial','Sol Ring','Forest'], hand=[],
                           grave=['Forest','Sol Ring'], r=random.Random(3),
                           access=lambda n,k:calls.append((n,k)),
                           logx=defaultdict(Counter), calls=calls)

class CreatureTutorTests(unittest.TestCase):
    def exercise_cast(self, target):
        import sim
        import run_accepted_exploratory as r
        four=r.base.engine.common.Four
        original=four.__init__
        observed={}
        def setup(table,*args,**kwargs):
            original(table,*args,**kwargs)
            g=table.g
            if target in g.lib:
                g.lib.remove(target)
                g.hand.append(target)
            for n in [n for n in g.lib if sim.land(n) and n not in sim.FETCH][:9]:
                g.lib.remove(n)
                g.playland(n)
            if target=="Eternal Witness":
                g.grave.append(g.lib.pop())
            before=list(g.grave)
            plan=g.payment(target)
            self.assertIsNotNone(plan)
            g.cast(target,plan)
            observed.update(tutors=g.logx['tutor'][target],before=before,
                            after=list(g.grave),hand=list(g.hand))
        four.__init__=setup
        try:
            old=next(n for n in r.base.engine.original_main if not sim.landopt(n))
            result=r.base.engine.task(('B4',dict(id=0,removed=[old],added=[target]),12000))
            self.assertNotEqual(result['outcome'],'error',result.get('error'))
            self.assertTrue(observed)
            return observed
        finally:
            four.__init__=original

    def test_spellseeker_integration(self):
        self.assertGreater(self.exercise_cast('Spellseeker')['tutors'],0)

    def test_witness_integration(self):
        result=self.exercise_cast('Eternal Witness')
        self.assertEqual(len(result['after']),len(result['before'])-1)
        self.assertIn(result['before'][0],result['hand'])

    def test_spellseeker_legal_targets(self):
        self.assertTrue(spellseeker_eligible('Arcane Denial'))
        self.assertFalse(spellseeker_eligible('Sol Ring'))
        self.assertFalse(spellseeker_eligible('Forest'))
        self.assertFalse(spellseeker_eligible('Overwhelming Stampede'))
    def test_search_restriction_and_tracking(self):
        g=fixture()
        n=search_to_hand(g,lambda x:x=='Arcane Denial',lambda g,c:c[0],'Spellseeker')
        self.assertEqual(n,'Arcane Denial')
        self.assertEqual(g.hand,[n])
        self.assertNotIn(n,g.lib)
        self.assertEqual(g.calls,[(n,'tutor')])
        self.assertEqual(g.logx['tutor']['Spellseeker'],1)
    def test_empty_search(self):
        g=fixture()
        self.assertIsNone(search_to_hand(g,lambda x:False,lambda g,c:c[0],'Spellseeker'))
        self.assertEqual(g.hand,[])
        self.assertEqual(len(g.lib),3)
    def test_illegal_choice(self):
        with self.assertRaises(ValueError):
            search_to_hand(fixture(),lambda x:x=='Forest',lambda g,c:'Sol Ring','Spellseeker')
    def test_return_is_not_draw_or_tutor(self):
        g=fixture()
        self.assertEqual(return_from_grave(g,lambda g,c:'Sol Ring'),'Sol Ring')
        self.assertEqual(g.grave,['Forest'])
        self.assertEqual(g.hand,['Sol Ring'])
        self.assertEqual(g.calls,[('Sol Ring','return')])
        self.assertEqual(len(g.lib),3)
