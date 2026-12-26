import unittest
from test_lab import low,high

class SharedCombat(unittest.TestCase):
 def fixtures(self):
  for build in (low,high):
   t=build()
   for p in t.players:p.answers.clear()
   t.players[2].life=6
   a=[t.add(1,'unit',3,3) for _ in range(2)]
   t.players[1].turns=5
   yield t,a
 def test_team_lethal(self):
  for t,a in self.fixtures():
   t.attack_willingness=lambda *args:0
   self.assertEqual(t.policy_attackers(1,a,[2],lambda *_:{}),(a,2))
 def test_tax(self):
  for t,a in self.fixtures():
   t.attack_tax=lambda j:2
   t.players[1].mana=2
   self.assertIsNone(t.policy_attackers(1,a,[2],lambda *_:{})[1])
 def test_protection(self):
  for t,a in self.fixtures():
   t.damage_prevented=lambda j:j==2
   self.assertIsNone(t.policy_attackers(1,a,[2],lambda *_:{})[1])
 def test_blocker(self):
  for t,a in self.fixtures():
   b=t.add(2,'unit',2,2)
   self.assertFalse(t.projected_kill(2,a,{a[0].uid:[b]}))
   a[0].traits=('double','trample')
   self.assertTrue(t.projected_kill(2,a,{a[0].uid:[b]}))
 def test_commander(self):
  for t,a in self.fixtures():
   x=t.add(1,'unit',3,3,commander=True)
   t.players[2].cmd_damage[x.uid]=18
   self.assertTrue(t.projected_kill(2,[x],{}))
   t.players[1].cmd_casts=2
   self.assertEqual(t.commander_price(1,3),7)
