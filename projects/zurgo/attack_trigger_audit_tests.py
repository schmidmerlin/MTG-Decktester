"""Attack declaration and Greaves priorities on the actual Zurgo pilot."""
import unittest
from projects.zurgo.sideboard_path_tests import table, permanent


class AttackTriggerAuditTests(unittest.TestCase):
    def test_caesar_triggers_without_attacking_and_chooses_two_modes(self):
        t=table("Caesar, Legion's Emperor",bracket='B4')
        caesar=permanent(t,"Caesar, Legion's Emperor")
        attacker=permanent(t,'Arabella, Abandoned Doll')
        t.token('Warrior',1,1)
        before=len(t.hand)
        attacks=[(attacker,1)]
        t.after_attackers(0,attacks)
        soldiers=[x for x,_ in attacks if 'Soldier' in getattr(x,'subtypes',())]
        self.assertEqual(len(soldiers),2)
        self.assertTrue(all('haste' in x.traits for x in soldiers))
        self.assertNotIn(caesar.uid,t.attacking)
        self.assertEqual(len(t.hand),before+1)

    def test_caesar_damage_mode_counts_created_tokens(self):
        t=table("Caesar, Legion's Emperor",bracket='B4')
        permanent(t,"Caesar, Legion's Emperor")
        attacker=t.token('Warrior',1,1)[0]
        t.token('Warrior',1,1,amount=2)
        before=[p.life for p in t.players]
        t.after_attackers(0,[(attacker,1)])
        self.assertEqual(sum(before[i]-t.players[i].life for i in range(1,4)),4)

    def test_adeline_any_attack_and_arabella_own_attack(self):
        t=table('Adeline, Resplendent Cathar','Arabella, Abandoned Doll',bracket='B4')
        permanent(t,'Adeline, Resplendent Cathar')
        arabella=permanent(t,'Arabella, Abandoned Doll')
        attacker=t.token('Warrior',1,1)[0]
        before=[p.life for p in t.players]
        attacks=[(attacker,1)]
        t.after_attackers(0,attacks)
        self.assertEqual(len(attacks),4)
        self.assertEqual([p.life for p in t.players],before)
        t.attacking.clear()
        t.after_attackers(0,[(arabella,1)])
        self.assertTrue(all(t.players[i].life<before[i] for i in range(1,4)))

    def test_isshin_doubles_any_and_own_once_per_trigger(self):
        t=table(bracket='B4')
        permanent(t,'Adeline, Resplendent Cathar')
        permanent(t,'Isshin, Two Heavens as One')
        attacker=t.token('Warrior',1,1)[0]
        attacks=[(attacker,1)]
        t.after_attackers(0,attacks)
        self.assertEqual(len(attacks),7)

    def test_greaves_prioritizes_sick_own_trigger_over_commander(self):
        t=table(bracket='B4')
        z=permanent(t,'Zurgo Stormrender')
        z.entered=t.players[0].turns-1
        a=permanent(t,'Arabella, Abandoned Doll')
        g=permanent(t,'Lightning Greaves')
        t.equip_greaves()
        self.assertEqual(g.attached_to,a.uid)
        self.assertIn('haste',a.traits)

    def test_greaves_does_not_prioritize_already_hasty_creature(self):
        t=table(bracket='B4')
        a=permanent(t,'Arabella, Abandoned Doll')
        permanent(t,'Rising of the Day')
        z=permanent(t,'Zurgo Stormrender')
        g=permanent(t,'Lightning Greaves')
        self.assertEqual(t.greaves_attack_priority(a,g),0)
        t.equip_greaves()
        self.assertEqual(g.attached_to,z.uid)

    def test_greaves_caesar_only_if_no_other_attacker_ready(self):
        t=table(bracket='B4')
        c=permanent(t,"Caesar, Legion's Emperor")
        g=permanent(t,'Lightning Greaves')
        self.assertEqual(t.greaves_attack_priority(c,g),1)
        u=t.token('Warrior',1,1,traits=('haste',))[0]
        self.assertTrue(t.ready(u))
        self.assertEqual(t.greaves_attack_priority(c,g),0)

    def test_ainok_commander_and_self_trigger_only_once(self):
        t=table(bracket='B4')
        a=permanent(t,'Ainok Strike Leader')
        z=permanent(t,'Zurgo Stormrender')
        attacks=[(a,1),(z,2)]
        t.after_attackers(0,attacks)
        goblins=[x for x,_ in attacks if 'Goblin' in getattr(x,'subtypes',())]
        self.assertEqual(len(goblins),3)


if __name__=='__main__':
    unittest.main()

class AttackConditionMatrixTests(unittest.TestCase):
    def test_declared_attacker_matrix(self):
        own = ['Zurgo Stormrender','Arabella, Abandoned Doll','Aurelia, the Warleader',
               'Hero of Bladehold','Hammers of Moradin','Mardu Siegebreaker',
               'Redoubled Stormsinger','Stadium Headliner','Voice of Victory',
               'Myrel, Shield of Argive',
               'Sephiroth, Fabled SOLDIER // Sephiroth, One-Winged Angel']
        any_attack = ['Adeline, Resplendent Cathar', "Caesar, Legion's Emperor",
                      'Endless Foot Assault', 'Karlach, Fury of Avernus']
        for name in own + any_attack:
            for self_attacks in (False, True):
                with self.subTest(card=name, self_attacks=self_attacks):
                    t=table(name,bracket='B4')
                    source=permanent(t,name)
                    attacker=source if self_attacks and source.kind=='unit' else t.token('Warrior',1,1)[0]
                    start=len(t.log)
                    t.after_attackers(0,[(attacker,1)])
                    queued=[e['ability'] for e in t.log[start:] if e['event']=='trigger_queued']
                    label='Karlach' if name.startswith('Karlach') else name
                    self.assertEqual(label in queued, name in any_attack or self_attacks)

    def test_conditional_attack_sources(self):
        for name,types in [('Anim Pakal, Thousandth Moon',('Warrior',)),
                           ('General Kreat, the Boltbringer',('Goblin',)),
                           ('Ainok Strike Leader',('Warrior',))]:
            with self.subTest(card=name):
                t=table(name,bracket='B4')
                source=permanent(t,name)
                other=t.token(types[0],1,1,types=types)[0]
                start=len(t.log)
                t.after_attackers(0,[(other,1)])
                queued=[e.get('ability') for e in t.log[start:] if e['event']=='trigger_queued']
                self.assertEqual(name in queued, name!='Ainok Strike Leader')

    def test_karlach_any_attack_first_combat_and_multiplier(self):
        t=table('Karlach, Fury of Avernus',bracket='B4')
        permanent(t,'Karlach, Fury of Avernus')
        permanent(t,'Isshin, Two Heavens as One')
        u=t.token('Warrior',1,1)[0]
        t.after_attackers(0,[(u,1)])
        self.assertEqual(t.extra_combats,2)
        t.attacking.clear()
        t.after_attackers(0,[(u,1)])
        self.assertEqual(t.extra_combats,2)

    def test_entering_attacking_does_not_trigger_own_attack(self):
        t=table(bracket='B4')
        permanent(t,'Isshin, Two Heavens as One')
        z=permanent(t,'Zurgo Stormrender')
        start=len(t.log)
        attacks=[(z,1)]
        t.after_attackers(0,attacks)
        self.assertEqual(sum(e.get('ability')=='Zurgo Stormrender' and
            e['event']=='trigger_queued' for e in t.log[start:]),2)
