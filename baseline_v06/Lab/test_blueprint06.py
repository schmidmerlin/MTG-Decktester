import unittest
from test_lab import high
class Blueprint(unittest.TestCase):
 def fixture(self):
  t=high()
  for p in t.players:p.board=[];p.answers.clear()
  t.counter_development=lambda *a:False;t.answer=lambda *a:False
  p=t.players[1];p.turns=7;p.mana=10;p.lands=7
  t.plans[1]['combat_used'].update(('Will','Sword','Assault'))
  return t
 def test_double(self):
  t=self.fixture();a=t.add(1,'unit',3,4,('flying','haste','vigilance'),True)
  b=t.add(1,'unit',3,3,('haste',))
  t.combat(1)
  self.assertEqual(sum(e['event']=='attack' for e in t.log),2)
 def test_trigger_survives(self):
  t=self.fixture();a=t.add(1,'unit',3,4,('haste',),True);b=t.add(1,'unit',3,3,('haste',))
  old=t.after_attackers
  def remove(i,attacks):
   old(i,attacks)
   if t.owner(a) is not None:t.remove(a,'exile','test',2)
  t.after_attackers=remove;t.combat(1)
  self.assertEqual(sum(e['event']=='attack' for e in t.log),2)
 def test_sword_connection(self):
  t=self.fixture();a=t.add(1,'unit',5,5,('haste',))
  s=t.add(1,'gear');s.name='Sword';s.attached_to=a.uid
  t.players[1].mana=0;t.combat(1)
  self.assertEqual(t.players[1].mana,7)
 def test_blocked_sword(self):
  t=self.fixture();a=t.add(1,'unit',2,2,('haste',))
  s=t.add(1,'gear');s.name='Sword';s.attached_to=a.uid
  for j in (0,2,3):t.add(j,'unit',8,8)
  t.players[1].mana=0;t.combat(1)
  self.assertFalse(any(e['event']=='sword_connection' for e in t.log))
 def test_engine_removal(self):
  t=self.fixture();x=t.add(1,'engine');x.name='Assault'
  t.remove(x,'destroy','Aura Shards',0)
  self.assertIsNone(t.named(1,'Assault'));self.assertTrue(t.named(1,'Assault') is None)
 def test_pressure_public(self):
  t=self.fixture();t.players[0].turns=6
  for _ in range(4):t.add(2,'unit',5,5)
  a=t.under_pressure(0);self.assertTrue(a['board']);self.assertFalse(a['combat'])
  t.players[0].life=10;self.assertTrue(t.under_pressure(0)['combat'])
