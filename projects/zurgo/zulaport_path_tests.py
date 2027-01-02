"""Zulaport Cutthroat tests on the actual B4 Zurgo pilot."""
import unittest
from projects.zurgo.sideboard_path_tests import table, mana, permanent

CARD = 'Zulaport Cutthroat'


class ZulaportPathTests(unittest.TestCase):
    def test_cast_and_use_in_main(self):
        t = table(CARD, bracket='B4')
        mana(t)
        t.hand = [CARD+'#1']
        t.play_main(allow_land=False)
        self.assertTrue(t.has_card(CARD))
        self.assertTrue(any(e['event']=='cast' and e['card']==CARD+'#1' for e in t.log))

    def test_own_token_and_self_death(self):
        t = table(CARD, bracket='B4')
        z = permanent(t, CARD)
        token = t.token('Warrior', 1, 1)[0]
        before = [p.life for p in t.players]
        t.remove_many([(z, 'destroy', 'wipe', 1), (token, 'destroy', 'wipe', 1)])
        self.assertEqual([p.life for p in t.players],
                         [before[0]+2, *(v-2 for v in before[1:])])
        self.assertEqual(sum(e['event']=='trigger_resolved' and e['ability']==CARD
                             for e in t.log), 2)

    def test_opponent_death_and_exile_do_not_trigger(self):
        t = table(CARD, bracket='B4')
        permanent(t, CARD)
        enemy = t.add(1, 'unit', 2, 2)
        token = t.token('Warrior', 1, 1)[0]
        before = [p.life for p in t.players]
        t.remove_many([(enemy, 'destroy', 'test', 0), (token, 'exile', 'test', 1)])
        self.assertEqual([p.life for p in t.players], before)

    def test_sacrifice_triggers_drain_and_life_gain(self):
        t = table(CARD, bracket='B4')
        permanent(t, CARD)
        outlet = permanent(t, 'Warren Soultrader')
        token = t.token('Warrior', 1, 1)[0]
        before = [p.life for p in t.players]
        self.assertTrue(t.sacrifice(outlet, token))
        self.assertEqual(t.players[0].life, before[0])
        self.assertEqual([p.life for p in t.players[1:]], [v-1 for v in before[1:]])


if __name__ == '__main__':
    unittest.main()
