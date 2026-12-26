import unittest,json,itertools
from test_profile_answers import inject
from profile_answers import Spell
from run import *
from records import require_card_evaluation
cards=load(ROOT/'probe.json')
def low():
 t=B3(('pilot','aggro','stompy','control_combo'),1,b3.calibrated());t.prepare(cards);return t
def high():
 t=B4(('pilot','board','control','spells'),1);t.setup();t.prepare(cards);return t
class Checks(unittest.TestCase):
 def test_v20(self):
  t=low();c=t.cfg
  self.assertEqual((c.combo_window_start,c.combo_window_base,c.combo_window_growth,c.combo_access_rate,c.profiles['control_combo'].answers),(11,.25,.065,.06,.52))
  self.assertEqual((c.aggro_token_chance,c.extra_token_chance,c.buff_access['aggro']),(.4,.2,.08))
  self.assertNotIn('value',t.allowed)
 def test_jetmir(self):
  t=low();x=t.add(1,'unit',5,4,('jetmir',),True)
  for _ in range(8):t.add(1,'unit',1,1)
  t._jetmir_combat=True;t.update_jetmir();self.assertIn('double',x.traits)
  inject(t,2,'remove',Spell('Beast Within',3));t.players[2].mana=3;t.respond_to_jetmir(1,x)
  self.assertIsNone(t.owner(x));self.assertEqual(t.players[2].mana,0)
  self.assertTrue(all(z.power==1 for z in t.units(1) if z.power!=3))
 def test_ghalta(self):
  t=low();t.players[2].cmd_casts=1;t.add(2,'unit',12,12)
  self.assertEqual(t.commander_cost(2),2)
 def test_prepared(self):
  self.assertEqual(sum(w*c for w,c,*_ in b4.PLANS.values()),7500)
  for i in range(90):
   p=b4.plan(i,1);self.assertIn(p['start'],(6,7,8));self.assertEqual(len(set(p['slots'])),b4.PLANS[p['kind']][2])
 def test_stop_delay(self):
  t=high();t.plans[1].update(enabled=True,start=6,line='tap');p=t.players[1];p.mana=4;p.turns=6
  x=t.add(0,'stax');t.attempt(1);self.assertFalse(t.plans[1]['done'])
  t.remove(x,'exile','test',1);t.focus='counter';t.plans[2]['slots']=[1]
  t.plans[2]['kind']='control'
  inject(t,2,'counter',Spell('Counterspell',2,'counter'))
  while random.Random(930000000+t.seed*400+100+1).randrange(100)>=60:t.seed+=1
  t.players[2].mana=2;t.attempt(1)
  self.assertFalse(t.plans[1]['enabled']);self.assertIsNone(t.winner);self.assertFalse(t.options(2,'counter'))
 def test_artifact_setup(self):
  t=high();t.plans[1].update(enabled=True,start=6,line='artifact')
  p=t.players[1];p.mana=5;p.turns=6;t.attempt(1)
  self.assertIsNone(t.winner);self.assertFalse(t.plans[1]['done'])
  t.remove(t.pieces(1,'part')[0],'exile','test',0)
  p.turns+=1;t.attempt(1);self.assertFalse(t.plans[1]['enabled']);self.assertIsNone(t.winner)
 def test_win(self):
  t=high();t.plans[1].update(enabled=True,start=6,line='ability');p=t.players[1];p.mana=4;p.turns=6
  t.attempt(1);self.assertEqual(t.winner,1)
 def test_outcomes(self):
  t=low();t.players[1].life=0;t.check();self.assertIsNone(t.winner)
  for p in t.players:p.life=0
  t.check();self.assertEqual(t.winner,-1)
 def test_zones(self):
  t=low();self.assertEqual(len(t.library)+len(t.hand),99)
  self.assertNotIn(t.cmd,t.library+t.hand)
  self.assertEqual(len(t.hand),7-max(0,t.mulls-1))
 def test_isolation(self):
  for bracket,pod in [('B4',['aggro']*3),('B3',['board']*3)]:
   with self.assertRaises(ValueError):game(bracket,cards,0,pod)
 def test_replay(self):
  for b in ('B3','B4'):
   a=game(b,cards,41);self.assertEqual(a,game(b,cards,41))
   self.assertEqual(len(a['records']),100)
   with self.assertRaises(ValueError):require_card_evaluation(a)
 def test_balanced(self):
  self.assertEqual(set(Counter(k for pod in schedule.pod_block(123) for k in pod[1:]).values()),{6})
 def test_all_triples(self):
  for b,pool in [('B3',b3.PROFILES),('B4',b4.PLANS)]:
   for j,pod in enumerate(itertools.combinations_with_replacement(pool,3)):
    r=game(b,cards,111+j,pod,j%4)
    self.assertIn(r['outcome'],('win','loss','draw','limit'))
    self.assertTrue(all(e['left']>=0 for e in r['events'] if 'left' in e))
    self.assertEqual(r['winner'] is None,r['outcome']=='limit')
if __name__=='__main__':unittest.main()
