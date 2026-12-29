"""Focused probes of the current pilot. Expected failures document open gaps."""
import unittest
from .full_tests import table, permanent, mana


class PlausibilityEdgeTests(unittest.TestCase):
    @unittest.expectedFailure
    def test_caesar_can_sacrifice_nontoken(self):
        t = table()
        c = permanent(t, "Caesar, Legion's Emperor")
        other = permanent(t, 'Adeline, Resplendent Cathar')
        t.after_attackers(0, [(c, 1)])
        self.assertIsNone(t.owner(other))

    @unittest.expectedFailure
    def test_clamp_can_equip_nontoken(self):
        t = table()
        creature = permanent(t, 'Stadium Headliner')
        clamp = permanent(t, 'Skullclamp')
        mana(t)
        t.activate_equipment()
        self.assertEqual(clamp.attached_to, creature.uid)

    @unittest.expectedFailure
    def test_firebender_counts_adeline_when_another_creature_attacks(self):
        t = table()
        permanent(t, 'Adeline, Resplendent Cathar')
        z = permanent(t, 'Zurgo Stormrender')
        asc = permanent(t, 'Firebender Ascension')
        t.after_attackers(0, [(z, 1)])
        self.assertEqual(getattr(asc, 'quest', 0), 2)

    def test_voice_restriction_is_inherited(self):
        t = table()
        permanent(t, 'Voice of Victory')
        t.active = 0
        self.assertFalse(t.answer(1, 'remove', 'combat'))

    def test_zurgo_attacking_token_exile_draws(self):
        t = table()
        permanent(t, 'Zurgo Stormrender')
        token = t.token('Warrior', 1, 1, attacking=1)[0]
        n = len(t.hand)
        t.remove(token, 'exile', 'test', 1)
        self.assertEqual(len(t.hand), n + 1)

    def test_trigger_order_depends_on_board_order(self):
        results = []
        for order in [("Caesar, Legion's Emperor", 'Redoubled Stormsinger'),
                      ('Redoubled Stormsinger', "Caesar, Legion's Emperor")]:
            t = table()
            cards = {name: permanent(t, name) for name in order}
            t.token('Soldier', 1, 1, attacking=1)
            t.after_attackers(0, [(cards[name], 1) for name in order])
            resolved = [e['ability'] for e in t.log if e['event'] == 'trigger_resolved'
                        and e.get('ability') in order]
            results.append((resolved, sum(x.token for x in t.units(0))))
        # Characterises the fixed order; a pilot choice is not exposed here.
        self.assertEqual(results[0][0], ['Redoubled Stormsinger', "Caesar, Legion's Emperor"])
        self.assertEqual(results[1][0], ["Caesar, Legion's Emperor", 'Redoubled Stormsinger'])
        self.assertLess(results[0][1], results[1][1])
