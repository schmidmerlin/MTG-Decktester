"""Ranger-Captain tutor and lock on the Zurgo game path."""
import unittest
from projects.zurgo.sideboard_path_tests import table, permanent


class RangerTutorTests(unittest.TestCase):
    def test_search_filters_and_prefers_early_sentinel(self):
        t=table('Ranger-Captain of Eos','Carrion Feeder','Stadium Headliner',
                'Esper Sentinel','Ragavan, Nimble Pilferer',bracket='B4')
        choices=['Carrion Feeder#1','Stadium Headliner#1','Esper Sentinel#1',
                 'Ragavan, Nimble Pilferer#1','Zurgo Stormrender#1']
        t.library=choices.copy()
        t.players[0].turns=3
        permanent(t,'Ranger-Captain of Eos')
        self.assertIn('Esper Sentinel#1',t.hand)
        self.assertNotIn('Esper Sentinel#1',t.library)
        self.assertTrue(any(e['event']=='reveal' and e.get('card')=='Esper Sentinel#1'
                            for e in t.log))

    def test_only_legal_creatures_and_no_sacrifice_priority(self):
        t=table('Ranger-Captain of Eos','Sol Ring','Carrion Feeder',
                'Stadium Headliner',bracket='B4')
        t.library=['Sol Ring#1','Carrion Feeder#1','Stadium Headliner#1']
        permanent(t,'Ranger-Captain of Eos')
        self.assertIn('Stadium Headliner#1',t.hand)
        self.assertIn('Sol Ring#1',t.library)

    def test_lock_blocks_noncreature_but_not_creature_cast(self):
        t=table('Ranger-Captain of Eos',bracket='B4')
        ranger=permanent(t,'Ranger-Captain of Eos')
        t.remove(ranger,'sacrifice','test',0)
        t.ranger_lock=True
        spell=t.opponent_card('Counterspell',1,types=('Instant',),zone='hand')
        creature=t.opponent_card('Creature',1,types=('Creature',),zone='hand')
        self.assertFalse(t.cast_opponent_spell(spell,lambda:None))
        self.assertTrue(t.cast_opponent_spell(creature,lambda:None))


if __name__=='__main__':
    unittest.main()
