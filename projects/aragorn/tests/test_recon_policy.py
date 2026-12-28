import unittest
from collections import Counter
import run_accepted_exploratory
from dual import Four
from reconnaissance_rules import withdraw_at_block

class ReconTests(unittest.TestCase):
    def setUp(self):
        self.t=Four(29100000,('board','ramp','graveyard'))
        self.g=self.t.g
        self.g.turn=4
        self.g.recon_metrics=Counter()
        self.g.board=[]
        self.p=self.g.addperm('Aragorn, the Uniter')
        self.p['turn']=1
        self.g.addperm('Reconnaissance')
        self.g._recon_attackers={self.p['id']}

    def test_recon_has_cast_priority(self):
        self.g.board=[p for p in self.g.board if p['n']!='Reconnaissance']
        self.assertGreater(self.g.priority('Reconnaissance'),0)
        self.assertEqual(self.g.priority('Reconnaissance'),8)

    def test_save_commander_before_damage(self):
        self.p['tap']=True
        self.assertTrue(withdraw_at_block(self.g,self.p,[10,0,False,1],5,0))
        self.assertFalse(self.p['tap'])
        self.assertNotIn(self.p['id'],self.g._recon_attackers)
        self.assertEqual(self.g.recon_metrics['withdrawals'],1)

    def test_do_not_withdraw_without_enchantment_or_when_disabled(self):
        self.g.recon_enabled=False
        self.assertFalse(withdraw_at_block(self.g,self.p,[10,0,False,1],5,0))
        self.g.recon_enabled=True
        self.g._recon_attackers.clear()
        self.assertFalse(withdraw_at_block(self.g,self.p,[10,0,False,1],5,0))

    def test_keep_safe_attack(self):
        self.assertFalse(withdraw_at_block(self.g,self.p,[1,0,False,1],5,0))

    def test_combat_withdrawal_prevents_damage(self):
        from unittest.mock import patch
        from series import Trial
        g=self.g
        g._recon_attackers=set()
        g.units=[[[10,False,False,1]],[],[]]
        with patch.object(g,'live',return_value=[0]), \
             patch.object(g,'select_attack',side_effect=lambda a:a), \
             patch.object(g,'assign',return_value=0), \
             patch.object(g,'combat_hp',return_value=[40,40,40]), \
             patch.object(g,'combat_cd',return_value=[0,0,0]):
            Trial.combat(g)
        self.assertIn(self.p,g.board)
        self.assertFalse(self.p['tap'])
        self.assertEqual(g.recon_metrics['withdrawals'],1)
        self.assertEqual(len(g.units[0]),1)

    def test_postcombat_mana_attribution(self):
        g=self.g
        p=g.addperm('Birds of Paradise');p['turn']=1;p['tap']=False
        g.combat_done=True
        g._recon_turn=g.turn;g._recon_returned={p['id']}
        plan=g.paycost((0,['G'],[]))
        self.assertIsNotNone(plan)
        g.pay(plan)
        self.assertEqual(g.recon_metrics['mana_activations_after_untap'],1)
        self.assertGreaterEqual(g.recon_metrics['mana_generated_after_untap'],1)

if __name__=='__main__':unittest.main()
