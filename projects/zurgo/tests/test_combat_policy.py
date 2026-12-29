import sys
import unittest
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from combat_policy import Body, Outlet, State, plan

class CombatPolicyTests(unittest.TestCase):
    def test_draw_before_recon(self):
        s = State((Body(1, True, True, 1, True),), (Outlet("bombardment", damage=1),),
                  (30,30,30), recon=True)
        self.assertTrue(plan(s)[0].startswith("sac 1"))

    def test_save_valuable_survivor(self):
        s = State((Body(1, False, True, 8),), (Outlet("altar", mana="CC"),),
                  (30,30,30), recon=True)
        self.assertEqual(plan(s)[0], "recon 1")

    def test_lethal_bombardment_overrides_board_value(self):
        s = State((Body(1, False, True, 8),), (Outlet("bombardment", damage=1),),
                  (1,30,30), recon=True)
        self.assertTrue(plan(s)[0].startswith("sac 1"))

    def test_mana_for_main2_not_retained_from_combat(self):
        s = State((Body(1, True, True, 1, True),), (Outlet("altar", mana="CC"),),
                  (30,30,30), mana_need=1)
        # With Zurgo, draw now has greater value than mana for a later play.
        self.assertTrue(plan(s)[0].startswith("sac 1"))
        s2 = State(s.bodies, s.outlets, s.life, zurgo_triggers=0, mana_need=2)
        self.assertEqual(plan(s2), ())  # Wait for main phase to produce mana.

    def test_no_sacrifice_for_healthy_board(self):
        s = State((Body(1,False,True,5),), (Outlet("altar",mana="CC"),), (30,30,30))
        self.assertEqual(plan(s), ())

    def test_main2_mana_can_outweigh_draw(self):
        s = State((Body(1,True,True,1,True),), (Outlet("altar",mana="CC"),),
                  (30,30,30), cards=7, mana_need=2)
        self.assertEqual(plan(s), ())

    def test_lethal_at_different_life_totals(self):
        for life in [(1, 25, 30), (1, 35, 40)]:
            s = State((Body(1,False,True,5),), (Outlet("bombardment",damage=1),), life)
            self.assertTrue(plan(s)[0].startswith("sac 1"))

if __name__ == '__main__': unittest.main()
