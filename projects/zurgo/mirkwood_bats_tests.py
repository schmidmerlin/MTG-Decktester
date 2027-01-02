"""Mirkwood Bats on the actual Zurgo pilot."""
import unittest
from projects.zurgo.sideboard_path_tests import table, mana, permanent


class MirkwoodBatsTests(unittest.TestCase):
    def test_cast_and_create_creature_and_treasure(self):
        t=table('Mirkwood Bats',bracket='B4')
        mana(t)
        t.hand=['Mirkwood Bats#1']
        t.play_main(allow_land=False)
        self.assertTrue(t.has_card('Mirkwood Bats'))
        before=[p.life for p in t.players]
        t.token('Warrior',1,1)
        t.treasure()
        self.assertEqual([p.life for p in t.players],[before[0],*(v-2 for v in before[1:])])

    def test_sacrifice_token_only(self):
        t=table('Mirkwood Bats','Warren Soultrader',bracket='B4')
        permanent(t,'Mirkwood Bats')
        outlet=permanent(t,'Warren Soultrader')
        victim=t.token('Warrior',1,1)[0]
        before=[p.life for p in t.players]
        self.assertTrue(t.sacrifice(outlet,victim))
        # Warren creates a Treasure as well as sacrificing the Warrior.
        self.assertEqual([p.life for p in t.players[1:]],[v-2 for v in before[1:]])

    def test_death_and_opponent_tokens_do_not_trigger(self):
        t=table('Mirkwood Bats',bracket='B4')
        permanent(t,'Mirkwood Bats')
        token=t.token('Warrior',1,1)[0]
        enemy=t.add(1,'unit',1,1,token=True)
        before=[p.life for p in t.players]
        t.remove_many([(token,'destroy','test',1),(enemy,'sacrifice','test',1)])
        self.assertEqual([p.life for p in t.players],before)

    def test_batch_and_delney(self):
        t=table('Mirkwood Bats','Delney, Streetwise Lookout',bracket='B4')
        permanent(t,'Mirkwood Bats')
        permanent(t,'Delney, Streetwise Lookout')
        before=[p.life for p in t.players]
        t.token('Warrior',1,1,amount=2)
        self.assertEqual([p.life for p in t.players[1:]],[v-4 for v in before[1:]])


if __name__=='__main__':
    unittest.main()
