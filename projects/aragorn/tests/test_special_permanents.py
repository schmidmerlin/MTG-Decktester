import unittest
import run_accepted_exploratory as r
import combined_extended_rules as rules
import sim


class SpecialPermanentTests(unittest.TestCase):
    def exercise(self,check):
        four=r.base.engine.common.Four;original=four.__init__;seen=[]
        def setup(t,*args,**kwargs):
            original(t,*args,**kwargs);check(t.g);seen.append(True)
        four.__init__=setup
        try:
            result=r.base.engine.task(('B4',dict(id=0,removed=[],added=[]),12034))
            self.assertNotEqual(result['outcome'],'error',result.get('error'))
            self.assertTrue(seen)
        finally:four.__init__=original

    def test_field_creates_two_two(self):
        def check(g):
            lands=[n for n in sim.LANDS if n!='Field of the Dead' and n not in sim.FETCH][:6]
            for n in lands:g.playland(n)
            g.playland('Field of the Dead')
            zombies=[p for p in g.board if p['token']=='zombie']
            self.assertEqual(len(zombies),1)
            self.assertEqual((zombies[0]['p'],zombies[0]['t']),(2,2))
        self.exercise(check)

    def test_chasm_upkeep(self):
        def check(g):
            g.playland('Forest');g.playland('Glacial Chasm')
            p=g.permanents('Glacial Chasm')[0]
            self.assertFalse(g.permanents('Forest'))
            g.life=10
            rules.chasm_upkeep(g);self.assertEqual(g.life,8)
            rules.chasm_upkeep(g);self.assertEqual(g.life,4)
            rules.chasm_upkeep(g);self.assertNotIn(p,g.board)
        self.exercise(check)

    def test_tabernacle_preserves_indestructible(self):
        def check(g):
            g.playland('The Tabernacle at Pendrell Vale')
            g.permanents('The Tabernacle at Pendrell Vale')[0]['tap']=True
            p=g.addperm('Toski, Bearer of Secrets');q=g.token()
            g.pool=[];g.floats=[];g.turn=3
            g.mainphase()
            self.assertIn(p,g.board);self.assertNotIn(q,g.board)
        self.exercise(check)
