import unittest
from test_lab import high
class Growth(unittest.TestCase):
 def test_growth_reset(self):
  t=high();q=t.plans[1];q.update(intent=True,enabled=False,start=6)
  t.players[1].turns=5;t.roll=lambda *a:1
  for k in range(3):t.start(1)
  self.assertEqual([e['chance'] for e in t.log if e['event']=='combo_readiness'],[.1,.2,.30000000000000004])
  t.reset_combo(1,'test')
  t.start(1)
  self.assertEqual([e['chance'] for e in t.log if e['event']=='combo_readiness'][-1],.1)
 def test_noncombo(self):
  t=high();t.plans[1].update(intent=False,enabled=False,start=6);t.players[1].turns=20;t.roll=lambda *a:0
  t.start(1);self.assertFalse(t.plans[1]['enabled'])
 def test_rebuild(self):
  t=high();q=t.plans[1];q.update(intent=True,enabled=True,start=6,line='artifact')
  t.players[1].turns=8;t.players[1].mana=10
  t.contest=lambda *a:True;t.attempt(1)
  self.assertFalse(q['enabled']);self.assertEqual(q['combo_age'],0)
  t.roll=lambda *a:0;t.start(1);self.assertTrue(q['enabled'])
