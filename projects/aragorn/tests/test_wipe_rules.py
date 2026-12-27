import unittest
import run_accepted_exploratory as r
import combined_card_rules as rules


class WipeTests(unittest.TestCase):
    def exercise(self,check):
        four=r.base.engine.common.Four;original=four.__init__;seen=[]
        def setup(t,*args,**kwargs):
            original(t,*args,**kwargs)
            for p in t.players:p.answers.clear()
            check(t,t.g);seen.append(True)
        four.__init__=setup
        try:
            result=r.base.engine.task(('B4',dict(id=0,removed=[],added=[]),12031))
            self.assertNotEqual(result['outcome'],'error',result.get('error'))
            self.assertTrue(seen)
        finally:four.__init__=original

    def test_overload_ignores_hexproof(self):
        def check(t,g):
            a=t.add(1,'unit',3,3,('hexproof',))
            b=t.add(2,'engine')
            rules.rift(g,True)
            self.assertIsNone(t.owner(a));self.assertIsNone(t.owner(b))
        self.exercise(check)

    def test_single_rift_respects_hexproof(self):
        def check(t,g):
            a=t.add(1,'unit',3,3,('hexproof',))
            rules.rift(g,False)
            self.assertEqual(t.owner(a),1)
        self.exercise(check)

    def test_farewell_exiles_without_targeting(self):
        def check(t,g):
            a=t.add(1,'unit',8,8,('hexproof',))
            b=t.add(2,'unit',5,5)
            rules.farewell(g)
            self.assertIsNone(t.owner(a));self.assertIsNone(t.owner(b))
        self.exercise(check)
