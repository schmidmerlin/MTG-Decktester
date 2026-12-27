import unittest
from collections import Counter
import run_accepted_exploratory as r


class ExtendedTests(unittest.TestCase):
    def exercise(self,check):
        four=r.base.engine.common.Four;original=four.__init__;seen=[]
        def setup(t,*args,**kwargs):
            original(t,*args,**kwargs);check(t,t.g);seen.append(True)
        four.__init__=setup
        try:
            result=r.base.engine.task(('B4',dict(id=0,removed=[],added=[]),12042))
            self.assertNotEqual(result['outcome'],'error',result.get('error'))
            self.assertTrue(seen)
        finally:four.__init__=original

    def test_arbiter_costs(self):
        def check(t,g):
            g.addperm('Grand Arbiter Augustin IV')
            self.assertEqual(t.tax(),1)
            a,b,_=g.cost_for("Eladamri's Call")
            self.assertEqual(a,0)
        self.exercise(check)

    def test_sylvan_destroys_noncreature(self):
        def check(t,g):
            for p in t.players:p.answers.clear()
            gear=t.add(1,'gear');cre=t.add(1,'unit',3,3)
            before=sum(p['land'] for p in g.board)
            g.enter_cre(g.addperm('Sylvan Primordial'))
            self.assertIsNone(t.owner(gear));self.assertEqual(t.owner(cre),1)
            self.assertEqual(sum(p['land'] for p in g.board),before+1)
        self.exercise(check)

    def test_kitten_blinks_etb(self):
        def check(t,g):
            g.addperm('Displacer Kitten')
            p=g.addperm('Loran of the Third Path')
            g.cast_triggers('Arcane Denial')
            q=g.permanents('Loran of the Third Path')[0]
            self.assertNotEqual(p['id'],q['id'])
        self.exercise(check)

    def test_gifts_and_intuition(self):
        for name,hand,grave in [('Gifts Ungiven',2,2),('Intuition',1,2)]:
            with self.subTest(name=name):
                def check(t,g):
                    h=len(g.hand);d=len(g.grave)
                    g.resolve(name)
                    self.assertEqual(len(g.hand)-h,hand)
                    self.assertEqual(len(g.grave)-d,grave)
                self.exercise(check)

    def test_jeska_both_modes(self):
        def check(t,g):
            g.addperm('Aragorn, the Uniter')
            before=len(g.lib);pool=len(g.pool)
            g.resolve("Jeska's Will")
            self.assertEqual(len(g.lib),before-3)
            self.assertGreater(len(g.pool),pool)
        self.exercise(check)

    def test_oracle_wins_when_library_empty(self):
        def check(t,g):
            saved=g.lib[:];g.lib=[]
            g.enter_cre(g.addperm("Thassa's Oracle"))
            self.assertEqual(t.winner,0)
            g.lib=saved;t.winner=None
        self.exercise(check)

    def test_breach_escape_and_led(self):
        def check(t,g):
            g.addperm('Underworld Breach');g.addperm("Lion's Eye Diamond")
            g.hand=['Forest'];g.grave=['Plains','Island','Mountain']
            self.assertTrue(g.extra_actions())
            self.assertNotIn("Lion's Eye Diamond",[p['n'] for p in g.board])
            self.assertIn('Forest',g.grave)
            self.assertTrue(set('UUU')<=set(g.pool))
        self.exercise(check)
