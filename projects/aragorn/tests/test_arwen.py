import unittest
import run_accepted_exploratory as r


class ArwenTests(unittest.TestCase):
    def test_enter_and_attack(self):
        four=r.base.engine.common.Four;original=four.__init__;seen=[]
        def setup(t,*args,**kwargs):
            original(t,*args,**kwargs)
            g=t.g
            a=g.token();b=g.token()
            p=g.addperm('Aragorn and Arwen, Wed')
            life=g.life
            g.enter_cre(p)
            self.assertEqual((a['counters'],b['counters'],p['counters']),(1,1,0))
            self.assertEqual(g.life-life,2)
            g.attacking([p])
            self.assertEqual((a['counters'],b['counters'],p['counters']),(2,2,0))
            self.assertEqual(g.life-life,4)
            seen.append(True)
        four.__init__=setup
        try:
            result=r.base.engine.task(('B4',dict(id=0,removed=[],added=[]),12018))
            self.assertNotEqual(result['outcome'],'error',result.get('error'))
            self.assertTrue(seen)
        finally:four.__init__=original
