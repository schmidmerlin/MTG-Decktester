import unittest, sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[3]/'baseline_v06/engine'))
from sim import Game

class JetmirThresholds(unittest.TestCase):
    def test_combat_thresholds(self):
        for count in (2,3,5,6,8,9):
            with self.subTest(creatures=count):
                g=Game(['Forest']*99, 37)
                g.board=[]; g.turn=2; g.guard=False
                j=g.addperm('Jetmir, Nexus of Revels')
                for _ in range(count-1):g.token('soldier')
                for p in g.board:p['turn']=1
                strikes=[]
                g.strike=lambda p,d: strikes.append((p['id'],d))
                g.combat()
                bonus=sum(count>=t for t in (3,6,9))
                expected={p['id']:(p['p']+bonus)*(2 if count>=9 else 1) for p in g.creatures()}
                self.assertEqual(dict(strikes),expected)
                self.assertTrue(all(p['tap']==(count<3) for p in g.creatures()))

if __name__=='__main__':unittest.main()
