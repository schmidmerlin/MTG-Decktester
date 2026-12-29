import sys
import unittest
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from token_combat_kernel import Object, TokenCombat


class KernelTests(unittest.TestCase):
    def test_siegebreaker_simultaneous_legend_rule(self):
        k = TokenCombat()
        k.create("Zurgo Stormrender", 3, legendary=True, attacking=True)
        self.assertEqual(k.draws, 6)
        self.assertEqual(len(k.board), 1)

    def test_isshin_separate_resolutions(self):
        k = TokenCombat()
        k.create("Zurgo Stormrender", 3, legendary=True, attacking=True)
        k.create("Zurgo Stormrender", 3, legendary=True, attacking=True)
        self.assertEqual(k.draws, 18)
        self.assertEqual(len(k.board), 1)

    def test_recon_before_sac_changes_trigger(self):
        z = Object(1, "Zurgo Stormrender", legendary=True)
        t = Object(2, "Warrior", token=True, attacking=True, tapped=True)
        k = TokenCombat([z,t]); k.recon(2); k.sacrifice(2,"ashnod")
        self.assertEqual((k.draws,k.life_loss,k.mana["C"]),(0,1,2))

    def test_sac_before_recon_draws(self):
        k = TokenCombat([Object(1,"Zurgo Stormrender"),Object(2,"Warrior",True,True)])
        k.sacrifice(2,"phyrexian")
        self.assertEqual((k.draws,k.life_loss),(1,0))

    def test_mana_empties_between_steps(self):
        k = TokenCombat([Object(1,"Warrior",True,True)])
        k.sacrifice(1,"tower"); k.main2()
        self.assertFalse(k.mana)

    def test_after_combat_departure_does_not_draw(self):
        k = TokenCombat([Object(1,"Zurgo Stormrender"),Object(2,"Warrior",True,True)])
        k.main2(); k.sacrifice(2,"bombardment")
        self.assertEqual((k.draws,k.life_loss),(0,1))

    def test_non_token_sacrifice_no_zurgo_trigger(self):
        k = TokenCombat([Object(1,"Zurgo Stormrender"),Object(2,"Creature")])
        k.sacrifice(2,"ashnod")
        self.assertEqual((k.draws,k.life_loss),(0,0))

    def test_invalid_recon_rejected(self):
        k = TokenCombat([Object(1,"Creature")])
        with self.assertRaises(ValueError): k.recon(1)


if __name__ == "__main__": unittest.main()
