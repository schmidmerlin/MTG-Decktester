"""Deterministic combat and postcombat checks for Face-Breaker."""
import unittest
from projects.zurgo.gc_explore_tests import table
from projects.zurgo.sideboard_path_tests import mana, permanent


class FaceBreakerTests(unittest.TestCase):
    def test_mobilize_avoids_large_blocker_and_spreads(self):
        t = table('Professional Face-Breaker', 'Zurgo Stormrender')
        permanent(t, 'Professional Face-Breaker')
        t.add(1, 'unit', 7, 7)
        attacks = []
        t.add_attack_tokens(attacks, 'Warrior', 1, 1, ('red',), 1, 2,
                            delayed=True, types=('Warrior',))
        self.assertEqual({j for _, j in attacks}, {2, 3})
        self.assertTrue(all(x.tapped and x.delayed for x, _ in attacks))

    def test_forced_defender_tokens_stay_with_specified_player(self):
        t = table('Professional Face-Breaker')
        permanent(t, 'Professional Face-Breaker')
        attacks = []
        t.add_attack_tokens(attacks, 'Human', 1, 1, ('white',), 1, types=('Human',))
        self.assertEqual([j for _, j in attacks], [1])

    def test_declared_attack_bonus_for_new_damage(self):
        t = table('Professional Face-Breaker')
        permanent(t, 'Professional Face-Breaker')
        a = t.token('Warrior', 1, 1)[0]
        self.assertGreater(t.attack_bonus(0, a, 1, 1, [], {}), 0)
        self.assertEqual(t.attack_bonus(0, a, 1, 0, [], {}), 0)

    def test_exile_is_available_in_postcombat_main(self):
        t = table('Professional Face-Breaker')
        permanent(t, 'Professional Face-Breaker')
        mana(t)
        t.treasure()
        key = next(k for k in t.library if t.cards[k]['name'] == 'Stadium Headliner')
        t.library.remove(key)
        t.library.append(key)
        t.hand = []
        t.phase = 'post'
        t.play_post_main()
        self.assertTrue(any(e['event'] == 'cast' and e.get('card') == key for e in t.log))
        self.assertNotEqual(t.zones.locations[key], 'library')

    def test_preserves_treasure_for_protection(self):
        t = table('Professional Face-Breaker')
        permanent(t, 'Professional Face-Breaker')
        t.hand = ["Teferi's Protection#1"]
        mana(t)
        for i, land in enumerate(t.lands()):
            land.tapped = i >= 2
        t.sync_mana()
        t.treasure()
        self.assertFalse(t.activate_facebreaker())
