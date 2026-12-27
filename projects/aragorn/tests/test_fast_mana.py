import unittest
from collections import Counter
import run_accepted_exploratory as r


class FastManaTests(unittest.TestCase):
    def exercise(self,check):
        four=r.base.engine.common.Four;original=four.__init__;seen=[]
        def setup(t,*args,**kwargs):
            original(t,*args,**kwargs);check(t.g);seen.append(True)
        four.__init__=setup
        try:
            result=r.base.engine.task(('B4',dict(id=0,removed=[],added=[]),12032))
            self.assertNotEqual(result['outcome'],'error',result.get('error'))
            self.assertTrue(seen)
        finally:four.__init__=original

    def test_monolith(self):self.rock('Grim Monolith')
    def test_vault(self):self.rock('Mana Vault')
    def rock(self,name):
        def check(g):
            p=g.addperm(name)
            plan=g.payment('Sol Ring');self.assertIsNotNone(plan)
            g.pay(plan)
            self.assertTrue(p['tap']);self.assertTrue(p['exhausted'])
            self.assertEqual(g.pool.count('C'),2)
        self.exercise(check)

    def test_chrome_imprints(self):
        def check(g):
            g.hand=['Chrome Mox','Arcane Denial']
            g.cast('Chrome Mox',g.payment('Chrome Mox'))
            p=g.permanents('Chrome Mox')[0]
            self.assertIn('U',p['imprint'])
            self.assertNotIn('Arcane Denial',g.hand+g.grave)
        self.exercise(check)

    def test_diamond_discards_land(self):
        def check(g):
            g.hand=['Mox Diamond','Forest']
            g.cast('Mox Diamond',g.payment('Mox Diamond'))
            self.assertIn('Forest',g.grave)
            self.assertTrue(g.has('Mox Diamond'))
        self.exercise(check)
