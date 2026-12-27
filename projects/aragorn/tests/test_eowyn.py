import unittest
import run_accepted_exploratory as r


class EowynTests(unittest.TestCase):
    def test_combat_trigger_once(self):
        four=r.base.engine.common.Four;original=four.__init__;seen=[]
        def setup(t,*args,**kwargs):
            original(t,*args,**kwargs);g=t.g;g.turn=5
            g.enter_cre(g.addperm('Éowyn, Shieldmaiden'))
            g.token('human')
            g.mainphase=lambda:None
            def combat():
                knights=[p for p in g.board if p['token']=='knight']
                seen.append(len(knights))
            g.combat=combat
            g.hero(5,4)
        four.__init__=setup
        try:
            result=r.base.engine.task(('B4',dict(id=0,removed=[],added=[]),12019))
            self.assertNotEqual(result['outcome'],'error',result.get('error'))
            self.assertTrue(seen)
            self.assertEqual(seen[0],2)
        finally:four.__init__=original
