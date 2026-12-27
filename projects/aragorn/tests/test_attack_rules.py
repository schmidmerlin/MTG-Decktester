import unittest
import run_accepted_exploratory as r


class AttackTests(unittest.TestCase):
    def exercise(self,check):
        four=r.base.engine.common.Four;original=four.__init__;seen=[]
        def setup(t,*args,**kwargs):
            original(t,*args,**kwargs);check(t,t.g);seen.append(True)
        four.__init__=setup
        try:
            result=r.base.engine.task(('B4',dict(id=0,removed=[],added=[]),12043))
            self.assertNotEqual(result['outcome'],'error',result.get('error'))
            self.assertTrue(seen)
        finally:four.__init__=original

    def test_bladehold(self):
        def check(t,g):
            p=g.addperm('Hero of Bladehold');q=g.token()
            a=[p,q];g.attacking(a)
            self.assertEqual(len(a),4)
            self.assertEqual(q['buff'],1)
            self.assertTrue(all(x['tap'] for x in a[2:]))
        self.exercise(check)

    def test_myrel(self):
        def check(t,g):
            p=g.addperm('Myrel, Shield of Argive')
            g.token('soldier')
            g.attacking([p])
            self.assertEqual(sum(q['token']=='artifact_soldier' for q in g.board),2)
            t.mirror()
            self.assertTrue(all('artifact' in x.card_types for x in t.pieces(0)
                                if x.ref.get('token')=='artifact_soldier'))
        self.exercise(check)

    def test_ruby(self):
        def check(t,g):
            p=g.addperm('Ruby, Daring Tracker');p['turn']=-1
            g.addperm('Adeline, Resplendent Cathar')['p']=4
            opts=next(z[1] for z in g.sources('Sol Ring') if z[0] is p)
            self.assertTrue(set('RG')<=set(opts))
            g.attacking([p]);self.assertEqual(p['buff'],2)
        self.exercise(check)

    def test_aurelia(self):
        def check(t,g):
            g.turn=5;g.forth_cast=False;g.combat_done=False;g.unblock=False;g.protected=False;g.stamp=False;p=g.addperm('Aurelia, the Warleader');p['turn']=0
            p['haste']=True
            g.select_attack=lambda a:a
            old=g.attacking;calls=[]
            def attacking(a):
                calls.append(True);return old(a)
            g.attacking=attacking
            g.combat()
            self.assertEqual(len(calls),2)
        self.exercise(check)

    def test_faramir_monarch(self):
        def check(t,g):
            g.addperm('Faramir, Steward of Gondor')
            g.enter_cre(g.addperm('Aragorn, the Uniter'))
            self.assertTrue(g.monarch)
        self.exercise(check)

    def test_neheb(self):
        def check(t,g):
            p=g.addperm('Neheb, Dreadhorde Champion')
            g.realhp=[40]*3;g.hits=[]
            g.hand=['Forest'];before=len(g.lib)
            g.recordhit(0,p,3)
            self.assertIn('Forest',g.grave)
            self.assertEqual(len(g.lib),before-1)
            self.assertIn('R',g.pool)
        self.exercise(check)
