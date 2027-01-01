import unittest,sys
from pathlib import Path
from collections import Counter
sys.path.insert(0,str(Path(__file__).resolve().parents[3]/'baseline_v06/engine'))
from sim import Game,cmd

class AragornCastFixture(unittest.TestCase):
    def test_green_white_spell_and_red_spell(self):
        g=Game(['Forest']*99,37)
        g.board=[];g.turn=4;g.guard=False;g.gr=Counter()
        g.addperm(cmd)
        g.ktarget=lambda targets:targets
        damage=[]
        g.damage=lambda amount,commander:damage.append((amount,commander))
        before=len(g.creatures())
        g.cast_triggers("Eladamri's Call")
        self.assertEqual(len(g.creatures())-before,1)
        self.assertEqual(sum(p['buff'] for p in g.creatures()),4)
        g.cast_triggers("Forth Eorlingas!")
        self.assertEqual(damage,[(3,False)])
        self.assertEqual(g.triggers['W'],2)
        self.assertEqual(g.triggers['G'],1)
        self.assertEqual(g.triggers['R'],1)

if __name__=='__main__':unittest.main()
