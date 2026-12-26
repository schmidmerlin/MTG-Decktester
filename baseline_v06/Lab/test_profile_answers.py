import unittest
from profile_answers import make_pool, Spell

def inject(t,i,kind,spell,pos=1):
 p=t.players[i];p.turns=4;p.mana=10
 p.response_pool=[dict(kind=kind,spell=spell,pos=pos,used=False)]
 t.refresh_answers(i)

class ProfileTests(unittest.TestCase):
 def test_colour_and_counts(self):
  from profile_answers import PROFILES
  for name in PROFILES:
   for seed in range(25):
    colors,pool=make_pool(name,seed,1)
    self.assertEqual(len({c['pos'] for c in pool}),len(pool))
    if 'U' not in colors:self.assertFalse(any(c['kind']=='counter' for c in pool))
    if name=='board':self.assertEqual(colors,'RW')
    for kind,idx in [('remove',1),('wipe',2),('counter',3)]:
     count=sum(c['kind']==kind for c in pool)
     self.assertTrue(any(v[0]==colors and v[idx][0]<=count<=v[idx][1] for v in PROFILES[name]))
 def test_finite_and_typed(self):
  from test_lab import low, high
  for factory in (low,high):
   t=factory()
   inject(t,1,'remove',Spell('Swords to Plowshares',1,'exile','creature'))
   rock=t.add_rock(2);unit=t.add(2,'unit',3,3)
   self.assertFalse(t.removal_legal(1,rock))
   self.assertTrue(t.removal_legal(1,unit))
   self.assertTrue(t.respond_remove(1,unit,'test'))
   self.assertIsNone(t.owner(unit))
   self.assertFalse(t.removal_legal(1,rock))
   self.assertEqual(t.players[1].mana,9)
 def test_counter_restriction(self):
  from test_lab import high
  t=high();inject(t,1,'counter',Spell('Negate',2,'counter','noncreature'))
  self.assertFalse(t.answer(1,'counter','commander'))
  self.assertTrue(t.answer(1,'counter','spell'))
  self.assertFalse(t.answer(1,'counter','spell'))
 def test_future_card_not_available(self):
  from test_lab import high
  t=high();inject(t,1,'remove',Spell('Test',2),90)
  self.assertFalse(t.answer(1,'remove','test'))
 def test_wipe_uses_one_card(self):
  from test_lab import high
  t=high();inject(t,1,'wipe',Spell('Toxic Deluge',3,'minus','creature','sorcery'))
  for _ in range(4):t.add(3,'unit',6,6)
  self.assertTrue(t.named_wipe(1))
  self.assertEqual(t.players[1].life,34)
  self.assertFalse(t.units(3))
  self.assertFalse(t.named_wipe(1))
