import unittest
import run_accepted_exploratory as r


class MoxTests(unittest.TestCase):
    def exercise(self,check):
        four=r.base.engine.common.Four;original=four.__init__;seen=[]
        def setup(t,*args,**kwargs):
            original(t,*args,**kwargs);check(t.g);seen.append(True)
        four.__init__=setup
        try:
            result=r.base.engine.task(('B4',dict(id=0,removed=[],added=[]),12015))
            self.assertNotEqual(result['outcome'],'error',result.get('error'))
            self.assertTrue(seen)
        finally:four.__init__=original

    def test_amber_legendary_colors(self):
        def check(g):
            g.addperm('Mox Amber')
            def opts():return [z[1] for z in g.sources('Sol Ring') if z[0]['n']=='Mox Amber']
            self.assertEqual(opts(),[])
            g.addperm('Aragorn, the Uniter')
            self.assertEqual(set(opts()[0]),set('WURG'))
        self.exercise(check)

    def test_opal_counts_artifact_creatures(self):
        def check(g):
            g.addperm('Mox Opal');g.addperm('Sol Ring')
            def opts():return [z[1] for z in g.sources('Sol Ring') if z[0]['n']=='Mox Opal']
            self.assertEqual(opts(),[])
            g.token('golem')
            self.assertEqual(set(opts()[0]),set('WURG'))
        self.exercise(check)
