import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / 'baseline_v06/engine'))
from attack_token_rules import (Permanent, attack_triggers, token_departure_triggers,
    death_triggers, sacrifice_triggers, enter_triggers, token_multiplier,
    sacrifice_cost_legal)


def creature(name, uid, power=3, token=False, subtypes=()):
    return Permanent(name, frozenset({'Creature'}), frozenset(subtypes),
                     power=power, token=token, uid=uid)


class AttackTokenTests(unittest.TestCase):
    def test_mobilize_doublers_add(self):
        z = creature('Zurgo Stormrender', 1)
        i = creature('Isshin, Two Heavens as One', 2)
        d = creature('Delney, Streetwise Lookout', 3)
        v = creature('Voice of Victory', 4, 2)
        triggers = attack_triggers([v], [z, i, d, v], [1, 2, 3])
        self.assertEqual([(t.effect, t.amount) for t in triggers], [('mobilize', 2)] * 3)

    def test_anim_triggers_even_when_not_attacking(self):
        a = creature('Anim Pakal, Thousandth Moon', 1)
        b = creature('Other', 2)
        g = creature('Gnome', 3, token=True, subtypes=('Gnome',))
        self.assertEqual([t.effect for t in attack_triggers([b], [a, b], [1])], ['anim'])
        self.assertEqual(attack_triggers([g], [a, g], [1]), [])

    def test_aurelia_only_first_combat(self):
        a = creature('Aurelia, the Warleader', 1)
        self.assertEqual(len(attack_triggers([a], [a], [1], first_attacks={1})), 1)
        self.assertEqual(attack_triggers([a], [a], [1], first_attacks=set()), [])

    def test_token_leaves_exile_also_triggers_zurgo(self):
        z = creature('Zurgo Stormrender', 1)
        t = creature('Warrior', 2, token=True)
        self.assertEqual(token_departure_triggers(t, [z], was_attacking=True)[0].effect, 'draw')
        self.assertEqual(token_departure_triggers(t, [z], was_attacking=False)[0].effect, 'opponents_lose_life')
        self.assertEqual(token_departure_triggers(creature('Card', 3), [z], was_attacking=True), [])

    def test_death_is_not_exile_or_sacrifice(self):
        t = creature('Token', 1, token=True)
        p = creature('Pitiless Plunderer', 2)
        m = creature('Mayhem Devil', 3)
        self.assertEqual(death_triggers(t, [t, p, m], destination='exile'), [])
        self.assertEqual([x.effect for x in death_triggers(t, [t, p, m])], ['treasure'])
        self.assertEqual([x.effect for x in sacrifice_triggers(t, [p, m])], ['ping'])
        self.assertEqual(death_triggers(t, [t, p], controller=1), [])

    def test_token_replacements_multiply(self):
        b = [creature('Mondrak, Glory Dominus', 1), Permanent('Elspeth, Storm Slayer', uid=2)]
        self.assertEqual(token_multiplier(b), 4)
        self.assertEqual(token_multiplier([]), 1)

    def test_sacrifice_cost_distinct_and_other(self):
        a, b, c = [creature(str(i), i) for i in range(3)]
        self.assertFalse(sacrifice_cost_legal('two_other_artifacts_or_creatures', [a, b], 0))
        self.assertFalse(sacrifice_cost_legal('two_other_artifacts_or_creatures', [b, b], 0))
        self.assertTrue(sacrifice_cost_legal('two_other_artifacts_or_creatures', [b, c], 0))
        self.assertTrue(sacrifice_cost_legal('creature', [a], 0))
        self.assertFalse(sacrifice_cost_legal('another_creature', [a], 0))

    def test_etb_does_not_trigger_purphoros_for_self(self):
        p = creature('Purphoros, God of the Forge', 1)
        c = creature('Soldier', 2, token=True)
        self.assertEqual(enter_triggers(p, [p]), [])
        self.assertEqual(enter_triggers(c, [p, c])[0].amount, 2)


if __name__ == '__main__':
    unittest.main()
