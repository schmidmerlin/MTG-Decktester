import unittest
from collections import Counter
import run_accepted_exploratory as r
from counter_policy import legal_counters


class CounterTests(unittest.TestCase):
    def test_legality(self):
        self.assertEqual(legal_counters('ability',0,0),[])
        self.assertNotIn('Flusterstorm',legal_counters('artifact',0,0))
        self.assertNotIn('Flusterstorm',legal_counters('spell',2,0))
        self.assertIn('Flusterstorm',legal_counters('spell',0,0))
        self.assertIn("Dovin's Veto",legal_counters('spell',0,0))

    def test_offer_compensation(self):
        four=r.base.engine.common.Four;original=four.__init__;seen=[]
        def setup(t,*args,**kwargs):
            original(t,*args,**kwargs);g=t.g
            g.hand=["An Offer You Can't Refuse"]
            g.pool.extend('U');g.floats.append(Counter())
            t.plans[1]['line']='spell';before=t.players[1].mana
            self.assertTrue(t.stop_combo(1))
            self.assertEqual(t.players[1].mana,before+2);seen.append(True)
        four.__init__=setup
        try:
            result=r.base.engine.task(('B4',dict(id=0,removed=[],added=[]),12029))
            self.assertNotEqual(result['outcome'],'error',result.get('error'))
            self.assertTrue(seen)
        finally:four.__init__=original

    def test_each_counter_on_spell(self):
        for card in ("Dovin's Veto","Flusterstorm","An Offer You Can't Refuse"):
            with self.subTest(card=card):
                four=r.base.engine.common.Four;original=four.__init__;seen=[]
                def setup(t,*args,**kwargs):
                    original(t,*args,**kwargs);g=t.g
                    g.hand=[card];g.pool.extend('WUU');g.floats.extend(Counter() for _ in range(3))
                    t.plans[1]['line']='spell';t.players[1].mana=0
                    seen.append(t.stop_combo(1))
                four.__init__=setup
                try:
                    result=r.base.engine.task(('B4',dict(id=0,removed=[],added=[]),12030))
                    self.assertNotEqual(result['outcome'],'error',result.get('error'))
                    self.assertEqual(seen,[True])
                finally:four.__init__=original

    def test_force_and_drain(self):
        for card,other,mana in [('Force of Will','Arcane Denial',''),('Mana Drain',None,'UU')]:
            with self.subTest(card=card):
                four=r.base.engine.common.Four;original=four.__init__;seen=[]
                def setup(t,*args,**kwargs):
                    original(t,*args,**kwargs);g=t.g
                    g.hand=[card]+([other] if other else [])
                    g.pool.extend(mana);g.floats.extend(Counter() for _ in mana)
                    t.plans[1]['line']='spell';t.line='spell';t.caster=1;life=g.life
                    self.assertTrue(t.answer(0,'counter','combo'))
                    if card=='Force of Will':
                        self.assertEqual(g.life,life-1);self.assertNotIn(other,g.hand)
                    else:self.assertEqual(g._drain_mana,6)
                    seen.append(True)
                four.__init__=setup
                try:
                    result=r.base.engine.task(('B4',dict(id=0,removed=[],added=[]),12033))
                    self.assertNotEqual(result['outcome'],'error',result.get('error'))
                    self.assertTrue(seen)
                finally:four.__init__=original
