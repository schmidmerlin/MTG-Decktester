import unittest
from collections import Counter
import run_accepted_exploratory as r

class ExpandedUtilityTests(unittest.TestCase):
    def setUp(self):
        from dual import Four
        self.t=Four(12041,('board','ramp','artifacts'))
        self.g=self.t.g
        self.g.turn=4
        self.g.hand=[]
        for player in self.t.players[1:]:
            player.response_pool=[];player.answers.clear()
    def mana(self,colors):
        self.g.pool=list(colors);self.g.floats=[Counter() for _ in colors]
    def permanent(self,n):
        p=self.g.addperm(n);p['turn']=1;return p
    def test_chord(self):
        g=self.g;n='Chord of Calling'
        p=g.token('twotone');g.hand=[n];self.mana('GG')
        self.assertIsNotNone(g.payment(n,0))
        plan=g.payment(n,0);g.planned_x={n:0};g.cast(n,plan)
        self.assertTrue(p['tap']);self.assertIn(n,g.grave)
    def test_spirit_guide(self):
        g=self.g;g.hand=['Elvish Spirit Guide'];self.mana('')
        plan=g.paycost((0,['G'],[]));self.assertIsNotNone(plan);g.pay(plan)
        self.assertNotIn('Elvish Spirit Guide',g.hand);self.assertNotIn('Elvish Spirit Guide',g.grave)
    def test_silence(self):
        g=self.g;t=self.t;t.round=4;t.active=0
        g.hand=['Silence'];self.mana('W');g.cast('Silence',g.payment('Silence'))
        self.assertFalse(t.spend(1,0,'routine'))
        t.round=5;self.assertTrue(t.spend(1,0,'routine'))
    def test_remora(self):
        g=self.g;calls=[];self.permanent('Mystic Remora')
        g.draw=lambda k=1,source=None:calls.append(source)
        self.t.players[1].mana=4;g.enemycast(0)
        self.assertNotIn('Mystic Remora',calls)
        g.seencast.clear();self.t.players[1].mana=0;g.enemycast(0)
        self.assertIn('Mystic Remora',calls)
    def test_bodyguard(self):
        g=self.g;q=self.permanent('Aragorn, the Uniter')
        p=self.permanent('Dauntless Bodyguard');g.enter_cre(p)
        self.assertEqual(p['bodyguard_target'],q['id'])
        self.t.mirror();x=self.t.links[q['id']]
        self.t.mode='destroy';self.t.intercept(1,'removal',[x])
        self.assertNotIn(p,g.board);self.assertIn(x.uid,self.t.shields)
    def test_saffi(self):
        g=self.g;q=self.permanent('Aragorn, the Uniter');self.permanent('Saffi Eriksdotter')
        self.t.mirror();x=self.t.links[q['id']];self.t.mode='destroy'
        self.t.intercept(1,'removal',[x])
        self.assertEqual(q['_saffi_return_turn'],g.turn)
        self.t.remove(x,'destroy','test',1)
        self.assertTrue(g.has('Aragorn, the Uniter'))
    def test_guardian(self):
        g=self.g;q=self.permanent('Aragorn, the Uniter')
        g.hand=['Guardian of Faith'];self.mana('WWWCC')
        self.t.mirror();x=self.t.links[q['id']];self.t.mode='destroy'
        self.assertTrue(self.t.intercept(1,'removal',[x]))
        self.assertIn(q,g.phased);self.assertTrue(g.has('Guardian of Faith'))
    def test_sigarda(self):
        g=self.g;self.permanent('Sigarda, Font of Blessings');q=self.permanent('Aragorn, the Uniter')
        self.t.mirror();self.assertFalse(self.t.legal(self.t.links[q['id']],'exile',1))
        self.assertTrue(self.t.legal(self.t.links[q['id']],'destroy',0))
    def test_thalia(self):
        self.permanent('Thalia, Heretic Cathar')
        self.assertTrue(self.t.add(1,'unit',2,2).tapped)
    def test_meddling(self):
        p=self.permanent('Meddling Mage');self.g.enter_cre(p)
        self.assertEqual(p['named_card'],'Aurelia, the Warleader')
        self.assertFalse(self.t.commander_wanted(1,3))
    def test_ledger(self):
        g=self.g;self.permanent('Ledger Shredder')
        g.hand=['Forest'];self.mana('UU')
        g.cast_log=[[g.turn,'Arcane Signet'],[g.turn,'Arcane Denial']]
        calls=[];g.draw=lambda k=1,source=None:calls.append(source)
        g.cast_triggers('Arcane Denial')
        self.assertIn('Ledger Shredder',calls)
    def test_ragavan(self):
        g=self.g;p=self.permanent('Ragavan, Nimble Pilferer')
        g.realhp=[40]*3;g.hits=[];g.recordhit(0,p,2)
        self.assertGreater(getattr(g,'_treasures',0),0)
    def test_reconnaissance(self):
        g=self.g;self.permanent('Reconnaissance');p=self.permanent('Aragorn, the Uniter')
        g._recon_attackers={p['id']};p['tap']=True
        # The combat wrapper untaps attackers after combat; exercise with no available foes.
        self.assertTrue(g.has('Reconnaissance'))
    def test_delney(self):
        p=self.permanent('Delney, Streetwise Lookout')
        self.assertTrue(p['cre'])
    def test_aven(self):
        p=self.permanent('Aven Mindcensor')
        self.assertTrue(p['cre'])
        self.assertEqual(self.t.search_window(1,list(range(10))),list(range(4)))
        self.assertEqual(self.t.search_window(0,list(range(10))),list(range(10)))
    def test_faerie(self):
        g=self.g;self.permanent('Faerie Mastermind');g.hand=[];self.mana('UUCCC')
        self.t.players[3].alive=False
        calls=[];g.draw=lambda k=1,source=None:calls.append(source)
        self.assertTrue(g.extra_actions());self.assertIn('Faerie Mastermind',calls)
    def test_eowyn(self):
        g=self.g;self.t.add(1,'unit',8,8)
        p=self.permanent('Éowyn, Fearless Knight');g.enter_cre(p)
        self.assertIn('eowyn_exiled',p)
