"""Focused tests for Zurgo-only defensive block adjustments."""
import unittest
from types import SimpleNamespace
from .zurgo_defense import ZurgoDefenseRules


class Policy:
    # Exercise the same method and its cooperative super call in a small MRO.
    def has_card(self, name):
        return name in self.cards_present

    def projected_kill(self, defender, group, blocks):
        return sum(a.power for a in group if not blocks.get(a.uid)) >= self.life

    def note(self, event, **kwargs):
        self.events.append((event, kwargs))


class Base(Policy):
    def after_blocks(self, attacker, attacks, blocks):
        self.parent_called = True


class TestPolicy(ZurgoDefenseRules, Base):
    pass


def unit(uid, power=1, tough=1, token=False, traits=()):
    return SimpleNamespace(uid=uid, power=power, tough=tough, token=token,
                           traits=traits, damage=0)


class ZurgoDefenseTests(unittest.TestCase):
    def setUp(self):
        self.p = TestPolicy.__new__(TestPolicy)
        self.p.cards_present = {'Zurgo Stormrender'}
        self.p.life = 20
        self.p.events = []
        self.a = unit(1, token=True)
        self.b = unit(2, power=2, tough=2)

    def apply(self, attacker=0, life=20):
        self.p.life = life
        blocks = {1: [self.b]}
        self.p.after_blocks(attacker, [(self.a, 1)], blocks)
        return blocks

    def test_declines_lethal_block_to_deny_draw(self):
        self.assertEqual(self.apply(), {})
        self.assertTrue(self.p.parent_called)
        self.assertEqual(self.p.events[0][0], 'zurgo_draw_denial')

    def test_blocks_lethal_attack(self):
        self.assertIn(1, self.apply(life=1))

    def test_other_attacker_or_no_zurgo_unchanged(self):
        self.assertIn(1, self.apply(attacker=2))
        self.p.cards_present.clear()
        self.assertIn(1, self.apply())

    def test_visible_outlet_keeps_generic_block(self):
        self.p.cards_present.add('Viscera Seer')
        self.assertIn(1, self.apply())

    def test_non_token_or_indestructible_unchanged(self):
        self.a.token = False
        self.assertIn(1, self.apply())
        self.a.token = True
        self.a.traits = ('indestructible',)
        self.assertIn(1, self.apply())


if __name__ == '__main__':
    unittest.main()
