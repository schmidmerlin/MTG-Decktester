"""Myrel's attack and turn restriction on the actual Zurgo pilot."""
import unittest
from projects.zurgo.sideboard_path_tests import table, permanent


class MyrelAuditTests(unittest.TestCase):
    def test_only_own_attack_creates_nonattacking_artifact_soldiers(self):
        t=table('Myrel, Shield of Argive',bracket='B4')
        myrel=permanent(t,'Myrel, Shield of Argive')
        t.token('Soldier',1,1,types=('Soldier',))
        other=t.token('Warrior',1,1)[0]
        t.after_attackers(0,[(other,1)])
        before={u.uid for u in t.units(0)}
        attacks=[(myrel,1)]
        t.after_attackers(0,attacks)
        new=[u for u in t.units(0) if u.uid not in before]
        self.assertEqual(len(new),2)  # Myrel and the existing Soldier
        self.assertIn('artifact',new[0].card_types)
        self.assertIn('Soldier',new[0].subtypes)
        self.assertNotIn(new[0].uid,t.attacking)
        self.assertEqual(len(attacks),1)

    def test_isshin_repeats_and_recounts_soldiers(self):
        t=table('Myrel, Shield of Argive',bracket='B4')
        myrel=permanent(t,'Myrel, Shield of Argive')
        permanent(t,'Isshin, Two Heavens as One')
        t.token('Soldier',1,1,types=('Soldier',))
        t.after_attackers(0,[(myrel,1)])
        # Myrel counts as a Soldier. First makes two, second sees four.
        self.assertEqual(sum('Soldier' in getattr(u,'subtypes',()) for u in t.units(0)),8)

    def test_opponent_spells_blocked_only_on_our_turn(self):
        t=table('Myrel, Shield of Argive',bracket='B4')
        myrel=permanent(t,'Myrel, Shield of Argive')
        t.active=0
        self.assertFalse(t.answer(1,'remove','combat'))
        card=t.opponent_card('Counterspell',1,colors=('U',),types=('Instant',),zone='hand')
        called=[]
        self.assertFalse(t.cast_opponent_spell(card,lambda:called.append(True)))
        self.assertEqual(card.zone,'hand')
        t.active=1
        self.assertTrue(t.cast_opponent_spell(card,lambda:called.append(True)))
        self.assertEqual(called,[True])
        t.active=0
        t.remove(myrel,'destroy','test',1)
        card=t.opponent_card('Counterspell',1,colors=('U',),types=('Instant',),zone='hand')
        self.assertTrue(t.cast_opponent_spell(card,lambda:called.append(True)))


if __name__=='__main__':
    unittest.main()
