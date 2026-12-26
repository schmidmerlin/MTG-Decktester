from test_lab import high as original_high
def high():
 t=original_high();t.players[1].archetype="ramp";t.plans[1]["kind"]="ramp";return t
import unittest
from test_profile_answers import inject
from profile_answers import Spell
class Regression(unittest.TestCase):
 def test_commander(self):
  t=high();p=t.players[1];p.turns=3;p.mana=3;t.plans[1]['enabled']=False;t.background(1)
  x=t.units(1)[0];self.assertTrue(x.commander);self.assertEqual(p.mana,0)
  t.remove(x,'exile','test',0);p.mana=5;p.turns=5;t.background(1)
  self.assertEqual(p.cmd_casts,2);self.assertEqual(p.mana,0)
 def test_reserved(self):
  t=high();p=t.players[1];p.turns=3;p.mana=3;t.plans[1].update(enabled=True,line='commander')
  t.background(1);self.assertEqual(p.cmd_casts,0)
 def test_single_use(self):
  t=high();inject(t,1,'remove',Spell('Swords to Plowshares',1,'exile','creature'))
  p=t.players[1];x=t.add(2,'unit',5,5);before=p.mana
  self.assertTrue(t.spot_action(1,x))
  self.assertEqual(t.players[2].life,45);self.assertEqual(p.mana,before-1)
  self.assertFalse(t.spot_action(1,t.add(2,'unit',2,2)))
 def test_no_free_counter(self):
  t=high();inject(t,2,'counter',Spell('Counterspell',2,'counter'),90)
  self.assertFalse(t.counter_development(0,'commander'))
 def test_reanimation(self):
  t=high();p=t.players[1];p.turns=4;p.mana=2;p.archetype='graveyard';t.roll=lambda i,n:0.1 if n==13 else 1
  t.background(1);self.assertEqual([x.power for x in t.units(1)],[4]);self.assertEqual(p.mana,0)
 def test_deluge(self):
  t=high();inject(t,1,'wipe',Spell('Toxic Deluge',3,'minus','creature','sorcery'))
  p=t.players[1];p.mana=3
  for _ in range(4):t.add(3,'unit',6,6)
  self.assertTrue(t.named_wipe(1));self.assertEqual(p.life,34);self.assertFalse(t.units(3))
 def test_finisher(self):
  t=high();p=t.players[1];p.turns=5;p.buff_seen=True;p.mana=4
  for _ in range(3):t.add(1,'unit',2,2)
  t.finisher(1);self.assertFalse(p.buff_used)
  p.turns+=1;t.finisher(1);self.assertFalse(p.buff_used)
  p.mana=5;t.finisher(1);self.assertTrue(p.buff_used);self.assertEqual(p.mana,0)
  self.assertTrue(all(t.ready(x) and x.power==4 and 'trample' in x.traits for x in t.units(1)))
  t.finish();self.assertEqual(t.units(1)[0].power,2)
  p.mana=5;t.finisher(1);self.assertEqual(p.mana,5)
 def test_stop_finisher(self):
  t=high();p=t.players[1];p.buff_seen=True
  for _ in range(3):t.add(1,'unit',2,2)
  inject(t,2,'counter',Spell('Counterspell',2,'counter'))
  p.turns=5;p.mana=5;t.finisher(1)
  self.assertTrue(p.buff_used);self.assertEqual(t.units(1)[0].power,2);self.assertEqual(t.players[2].mana,8)
