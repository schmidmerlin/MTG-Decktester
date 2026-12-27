import unittest
import run_accepted_exploratory as r
from collections import Counter


class PermanentTests(unittest.TestCase):
    def exercise(self,check):
        four=r.base.engine.common.Four;original=four.__init__;seen=[]
        def setup(t,*args,**kwargs):
            original(t,*args,**kwargs);check(t,t.g);seen.append(True)
        four.__init__=setup
        try:
            result=r.base.engine.task(('B4',dict(id=0,removed=[],added=[]),12027))
            self.assertNotEqual(result['outcome'],'error',result.get('error'))
            self.assertTrue(seen)
        finally:four.__init__=original

    def test_seedborn_untaps_on_opponent_turn(self):
        def check(t,g):
            g.addperm('Seedborn Muse')
            g.playland('Forest');p=g.permanents('Forest')[0];p['tap']=True
            t.start(1)
            self.assertFalse(p['tap'])
        self.exercise(check)

    def test_rhystic_pays_or_draws(self):
        def check(t,g):
            g.addperm('Rhystic Study');calls=[]
            g.draw=lambda k=1,source=None:calls.append(source)
            t.players[1].mana=0;g.enemycast(0)
            self.assertIn('Rhystic Study',calls)
            calls.clear();t.players[1].mana=2;g.enemycast(0)
            self.assertNotIn('Rhystic Study',calls)
            self.assertEqual(t.players[1].mana,1)
        self.exercise(check)

    def test_tithe_creates_spendable_treasure(self):
        def check(t,g):
            g.addperm('Smothering Tithe')
            t.players[1].lands=0;t.players[1].rocks=0
            t.start(1)
            self.assertEqual(getattr(g,'_treasures',0),1)
            g.pool=[];g.floats=[]
            self.assertTrue(any(s[2]=='treasure' for s in g.sources('Sol Ring')))
        self.exercise(check)

    def test_survival_discards_and_searches(self):
        def check(t,g):
            g.addperm('Survival of the Fittest')
            target='Beast Whisperer'
            if target in g.hand:g.hand.remove(target);g.lib.append(target)
            discard='Adeline, Resplendent Cathar'
            if discard in g.lib:g.lib.remove(discard)
            g.hand=[discard]
            g.pool.append('G');g.floats.append(Counter())
            self.assertTrue(g.extra_actions())
            self.assertIn(discard,g.grave)
            self.assertEqual(len(g.hand),1)
            self.assertNotEqual(g.hand[0],discard)
        self.exercise(check)
