import unittest
from collections import Counter
import run_accepted_exploratory as r


class ProtectionTests(unittest.TestCase):
    def exercise(self,name,kind,destroy,colors=()):
        four=r.base.engine.common.Four;original=four.__init__;seen={}
        def setup(t,*args,**kwargs):
            original(t,*args,**kwargs);g=t.g
            p=g.addperm('Adeline, Resplendent Cathar')
            q=g.addperm('Birds of Paradise')
            g.hand=[name]
            g.pool.extend('WURGCC');g.floats.extend(Counter() for _ in range(6))
            t._defending_colors=set(colors)
            opts=g.options(kind,[p,q],destroy)
            self.assertIn(name,opts)
            used,ids=g.defend([p,q],opts,1)
            seen.update(used=used,ids=ids,hand=g.hand[:])
        four.__init__=setup
        try:
            result=r.base.engine.task(('B4',dict(id=0,removed=[],added=[]),12028))
            self.assertNotEqual(result['outcome'],'error',result.get('error'))
            self.assertEqual(seen['used'],name)
            self.assertNotIn(name,seen['hand'])
        finally:four.__init__=original

    def test_heroic(self):self.exercise('Heroic Intervention','wipe',True)
    def test_boros(self):self.exercise('Boros Charm','wipe',True)
    def test_tamiyo(self):self.exercise("Tamiyo's Safekeeping",'spot',True)
    def test_veil(self):self.exercise('Veil of Summer','spot',False,'U')
    def test_teferi(self):self.exercise("Teferi's Protection",'wipe',False)
