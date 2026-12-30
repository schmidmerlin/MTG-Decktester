"""Focused regressions for Zurgo's linked exile and pilot choices."""
import unittest
from unittest.mock import patch
from .full_tests import table, permanent, mana


class DecisionRegressionTests(unittest.TestCase):
    def test_mardu_keeps_commander_exiled_until_return(self):
        t = table('B4')
        z = permanent(t, 'Zurgo Stormrender')
        m = permanent(t, 'Mardu Siegebreaker')
        self.assertEqual(t.zones.locations[t.cmd], 'exile')
        self.assertFalse(any(x.commander for x in t.units(0)))
        mana(t)
        self.assertFalse(t.cast_action(t.cmd))
        t.remove(m, 'destroy', 'test', 1)
        self.assertEqual(t.zones.locations[t.cmd], 'battlefield')
        self.assertEqual(sum(x.commander for x in t.units(0)), 1)

    def test_mardu_does_not_return_a_different_zone_incarnation(self):
        t = table('B4')
        permanent(t, 'Zurgo Stormrender')
        m = permanent(t, 'Mardu Siegebreaker')
        t.zones.move(t.cmd, 'command')
        t.zones.move(t.cmd, 'exile')
        t.remove(m, 'destroy', 'test', 1)
        self.assertFalse(any(x.commander for x in t.units(0)))

    def test_mardu_source_gone_before_etb_does_nothing(self):
        t = table()
        z = permanent(t, 'Zurgo Stormrender')
        m = permanent(t, 'Mardu Siegebreaker')
        t.remove(m, 'destroy', 'test', 1)
        t.link_creature(m)
        self.assertIsNotNone(t.owner(z))

    def test_mardu_copies_are_sacrificed_at_end_step(self):
        t = table()
        permanent(t, 'Pitiless Plunderer')
        m = permanent(t, 'Mardu Siegebreaker')
        attacks = [(m, 1)]
        t.resolve_attack(m, 'Mardu Siegebreaker', 1, [], [1, 2, 3], attacks)
        copies = [u for u in t.units(0) if u.token and getattr(u, 'delayed', False)]
        self.assertEqual(len(copies), 3)
        self.assertTrue(all(u.uid not in t.delayed_exile for u in copies))
        self.assertTrue(all(u.uid in t.attacking for u in copies))

    def test_untimely_only_targets_defending_seats_and_legal_blockers(self):
        t = table()
        a = permanent(t, 'Zurgo Stormrender')
        relevant = t.add(1, 'unit', 2, 2)
        t.add(2, 'unit', 9, 9)
        tapped = t.add(1, 'unit', 8, 8)
        tapped.tapped = True
        t.hand = ['Untimely Malfunction#1']
        with patch.object(t, 'cast_action', return_value=True) as cast:
            t.before_blockers(0, [(a, 1)])
        self.assertEqual(cast.call_args.kwargs['targets'], [relevant])

    def test_untimely_not_wasted_without_defending_blocker(self):
        t = table()
        a = permanent(t, 'Zurgo Stormrender')
        t.add(2, 'unit', 9, 9)
        t.hand = ['Untimely Malfunction#1']
        with patch.object(t, 'cast_action', return_value=True) as cast:
            t.before_blockers(0, [(a, 1)])
        cast.assert_not_called()

    def test_sephiroth_can_sacrifice_expendable_nontoken(self):
        t = table()
        s = permanent(t, 'Sephiroth, Fabled SOLDIER // Sephiroth, One-Winged Angel')
        victim = t.add(0, 'unit', 1, 1)
        before = len(t.hand)
        t.seph_sacrifice(s)
        self.assertIsNone(t.owner(victim))
        self.assertEqual(len(t.hand), before + 1)

    def test_redoubled_resolves_after_token_makers_and_caesar(self):
        t = table()
        r = permanent(t, 'Redoubled Stormsinger')
        c = permanent(t, "Caesar, Legion's Emperor")
        z = permanent(t, 'Zurgo Stormrender')
        t.after_attackers(0, [(r, 1), (c, 1), (z, 1)])
        resolved = [e['ability'] for e in t.log if e['event'] == 'trigger_resolved']
        self.assertLess(resolved.index('Zurgo Stormrender'), resolved.index('Redoubled Stormsinger'))
        self.assertLess(resolved.index("Caesar, Legion's Emperor"), resolved.index('Redoubled Stormsinger'))

    def test_yawgmoth_preserves_life_floor(self):
        t = table()
        permanent(t, 'Yawgmoth, Thran Physician')
        t.token('Warrior', 1, 1)
        t.players[0].life = 5
        t.activate_extra()
        self.assertEqual(t.players[0].life, 5)
        self.assertTrue(any(x.token for x in t.units(0)))


if __name__ == '__main__':
    unittest.main()
