"""Focused tests for abstract opponent permanent mana values."""
import unittest
from core import Table, State, modeled_mana_value


class ManaValueTests(unittest.TestCase):
    def test_permanent_defaults(self):
        for kind, value in {'land': 0, 'mana_rock': 2, 'unit': 2,
                            'engine': 3, 'stax': 3, 'fort': 3,
                            'part': 3, 'gear': 2}.items():
            self.assertEqual(modeled_mana_value(kind), value)

    def test_commander_values(self):
        self.assertEqual(modeled_mana_value('unit', ('ghalta',), True), 12)
        self.assertEqual(modeled_mana_value('unit', ('jetmir',), True), 4)
        self.assertEqual(modeled_mana_value('unit', commander=True), 4)

    def test_tokens_and_power_independence(self):
        table = Table.__new__(Table)
        table.uid = 0
        table.players = [State(0, 'pilot'), State(1, 'aggro')]
        table.round = table.active = 0
        table.log = []
        small = table.add(1, 'unit', 1, 1, token=True)
        large = table.add(1, 'unit', 12, 12)
        self.assertEqual(small.mana_value, 0)
        self.assertEqual(large.mana_value, 2)
        large.power += 5
        self.assertEqual(large.mana_value, 2)


if __name__ == '__main__':
    unittest.main()
