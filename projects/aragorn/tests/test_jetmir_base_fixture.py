import unittest, sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[3]/'baseline_v06/engine'))
from sim import Game
import common
from unittest.mock import patch

class JetmirThresholds(unittest.TestCase):
    def setUp(self):
        # The base fixture does not require Jetmir in the submitted card pool.
        card = {'name':'Jetmir, Nexus of Revels', 'type_line':'Legendary Creature — Cat Demon',
                'power':'5', 'toughness':'4', 'mana_cost':'{1}{R}{G}{W}', 'cmc':4,
                'colors':['R','G','W'], 'color_identity':['R','G','W'],
                'oracle_text':'Creatures you control get bonuses for 3, 6 and 9 creatures.'}
        p = patch.dict(common.cards, {card['name']:card})
        p.start(); self.addCleanup(p.stop)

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
