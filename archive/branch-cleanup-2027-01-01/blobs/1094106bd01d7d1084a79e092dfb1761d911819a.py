import unittest
from .resolution import PriorityAction, PriorityWindow, ZoneLedger, apnap_order
from .full_tests import table, mana


class ResolutionTests(unittest.TestCase):
    def test_passes_reset_after_action(self):
        visits, stack = [], []
        def choose(seat):
            visits.append(seat)
            if seat == 1 and not stack:
                return PriorityAction('response', lambda s: s.append('spell'), lambda: True)
        PriorityWindow([0, 1, 2, 3], 0).run(choose, stack)
        self.assertEqual(visits, [0, 1, 2, 3, 0, 1])
        self.assertEqual(stack, ['spell'])

    def test_illegal_action_rejected(self):
        with self.assertRaises(ValueError):
            PriorityWindow([0], 0).run(
                lambda _: PriorityAction('illegal', lambda s: None, lambda: False), [])

    def test_apnap_and_incarnations(self):
        self.assertEqual(apnap_order([0, 3, 1, 2], 2, lambda x: x), [2, 3, 0, 1])
        z = ZoneLedger()
        ref = z.move('card', 'hand')
        z.move('card', 'exile')
        z.move('card', 'hand')
        self.assertFalse(z.valid(ref))
        with self.assertRaises(ValueError):
            z.move('card', 'unknown')

    def test_cast_and_departure_update_ledger(self):
        t = table()
        mana(t)
        self.assertTrue(t.cast_action(t.cmd))
        ref = t.zones.move(t.cmd, 'battlefield')
        z = next(x for x in t.units(0) if x.commander)
        t.remove(z, 'destroy', 'test', 1)
        self.assertFalse(t.zones.valid(ref))
        self.assertEqual(t.zones.locations[t.cmd], 'command')
