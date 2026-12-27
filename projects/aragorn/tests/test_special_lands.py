import unittest
import run_accepted_exploratory as r


class SpecialLandTests(unittest.TestCase):
    def exercise(self, check):
        four=r.base.engine.common.Four
        original=four.__init__;seen=[]
        def setup(table,*args,**kwargs):
            original(table,*args,**kwargs)
            g=table.g
            check(g);seen.append(True)
        four.__init__=setup
        try:
            result=r.base.engine.task(('B4',dict(id=0,removed=[],added=[]),12011))
            self.assertNotEqual(result['outcome'],'error',result.get('error'))
            self.assertTrue(seen)
        finally:four.__init__=original

    def test_tomb_mana_and_life(self):
        def check(g):
            g.playland('Ancient Tomb')
            before=g.life
            plan=g.payment('Sol Ring')
            self.assertIsNotNone(plan)
            g.pay(plan)
            self.assertEqual(g.life,before-2)
            self.assertIn('C',g.pool)
        self.exercise(check)

    def test_workshop_restriction(self):
        def check(g):
            g.playland("Mishra's Workshop")
            p=g.permanents("Mishra's Workshop")[0]
            self.assertEqual(g.land_options(p,'Sol Ring')[0],['CCC'])
            self.assertEqual(g.land_options(p,'Arcane Denial')[0],[])
            self.assertIsNotNone(g.payment('Sol Ring'))
            self.assertIsNone(g.payment('Arcane Denial'))
        self.exercise(check)

    def test_sanctum_counts_enchantments(self):
        def check(g):
            g.playland("Serra's Sanctum")
            p=g.permanents("Serra's Sanctum")[0]
            self.assertEqual(g.land_options(p)[0],[])
            g.addperm('Aura Shards')
            self.assertEqual(g.land_options(p)[0],['W'])
        self.exercise(check)
