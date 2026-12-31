"""Focused game-path evidence for the requested pool and replacement effects."""
import unittest
from projects.zurgo.sideboard_path_tests import table, mana, permanent


class GcPoolValidationTests(unittest.TestCase):
    def test_stride_artifact_batch_and_persistent_tokens(self):
        t = table('Stridehangar Automaton', 'Myrel, Shield of Argive')
        permanent(t, 'Stridehangar Automaton')
        made = t.token('Soldier', 1, 1, types=('Soldier', 'Artifact'), amount=3)
        soldiers = [x for x in made if 'Soldier' in x.subtypes]
        thopters = [x for x in made if 'Thopter' in x.subtypes]
        self.assertEqual((len(soldiers), len(thopters)), (3, 1))
        t.refresh_board()
        self.assertEqual((thopters[0].power, thopters[0].tough), (2, 2))
        self.assertTrue(all(not x.delayed for x in made))
        t.own_turn()
        self.assertTrue(all(t.owner(x) == 0 for x in made))

    def test_stride_inherits_delayed_sacrifice_only_for_artifact_event(self):
        t = table('Stridehangar Automaton')
        permanent(t, 'Stridehangar Automaton')
        made = t.token('Gnome', 1, 1, types=('Gnome', 'Artifact'), delayed=True)
        self.assertEqual(len(made), 2)
        persistent = t.token('Soldier', 1, 1, types=('Soldier',))[0]
        self.assertTrue(all(x.delayed for x in made))
        self.assertFalse(persistent.delayed)
        t.own_turn()
        self.assertTrue(all(t.owner(x) is None for x in made))
        self.assertEqual(t.owner(persistent), 0)

    def test_assault_requires_two_red_and_consumes_mana(self):
        t = table('Aggravated Assault')
        permanent(t, 'Aggravated Assault')
        u = t.token('Soldier', 2, 2)[0]
        u.tapped = True
        for land in t.lands():
            land.tapped = True
        t.floating = list('RWWW')
        t.sync_mana()
        t.phase = 'post'
        t.play_post_main()
        self.assertFalse(any(e['event'] == 'additional_combat' and
                             e.get('source') == 'Aggravated Assault' for e in t.log))

    def test_assault_repeated_payments_untap_before_combat(self):
        t = table('Aggravated Assault')
        permanent(t, 'Aggravated Assault')
        u = t.token('Soldier', 2, 2)[0]
        u.tapped = True
        t.zones.move(t.cmd, 'exile')  # Keep the commander out of this mana fixture.
        for land in t.lands():
            land.tapped = True
        red = [land for land in t.lands() if t.name(land) == 'Mountain']
        other = [land for land in t.lands() if t.name(land) != 'Mountain']
        for land in red[:4] + other[:6]:
            land.tapped = False
        t.floating.clear()
        t.sync_mana()
        t.phase = 'post'
        t.play_post_main()
        activations = [e for e in t.log if e['event'] == 'additional_combat'
                       and e.get('source') == 'Aggravated Assault']
        self.assertEqual(len(activations), 2)
        payments = [e for e in t.log if e['event'] == 'mana' and
                    e.get('reason') == 'Aggravated Assault']
        self.assertEqual(len(payments), 2)
        self.assertTrue(all(e['cost'] == 5 for e in payments))


if __name__ == '__main__':
    unittest.main()
