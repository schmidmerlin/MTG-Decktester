import unittest
from dual import Four
from card06 import GAL,SEL,YAV
class Cards(unittest.TestCase):
 def setUp(self):
  self.t=Four(1312000,['board','ramp','control']);self.g=self.t.g
  self.g.board=[];self.g.hand=[];self.g.pool=[];self.g.floats=[];self.g.turn=5;self.g.round=5
 def test_galadriel(self):
  g=self.g;g.addperm(GAL);g.token();g.token();g.token();g.token()
  modes=[e['mode'] for e in self.t.log if e['event']=='card_mode']
  self.assertEqual(set(modes),{'draw','mana','counters'});self.assertEqual(len(modes),3)
 def test_selvala_payment(self):
  g=self.g;p=g.addperm(SEL);p['turn']=1
  g.addperm('Forest');g.addperm('Aragorn, the Uniter');g.hand=['Arcane Signet']
  before=len(g.pool);self.assertTrue(g.extra_actions())
  self.assertTrue(p['tap']);self.assertEqual(len(g.pool)-before,5)
 def test_yavimaya(self):
  g=self.g;g.addperm(YAV);p=g.addperm('Gemstone Caverns')
  self.assertIn('G',g.land_options(p,'Arcane Signet')[0])
 def test_fetch(self):
  from sim import FETCH
  self.assertEqual(FETCH['Bloodstained Mire'],('Swamp','Mountain'))
