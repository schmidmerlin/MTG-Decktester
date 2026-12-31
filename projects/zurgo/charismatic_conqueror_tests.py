"""Deterministic checks of Charismatic Conqueror on the Zurgo game path."""
import unittest

from projects.zurgo.gc_explore_tests import table
from projects.zurgo.sideboard_path_tests import permanent


class CharismaticConquerorTests(unittest.TestCase):
    def setup_conqueror(self):
        t = table('Charismatic Conqueror')
        source = permanent(t, 'Charismatic Conqueror')
        return t, source

    @staticmethod
    def vampires(t):
        return [x for x in t.units(0) if x.token and 'Vampire' in x.subtypes]

    def test_vigilance_and_creature_tap_choice(self):
        t, source = self.setup_conqueror()
        self.assertIn('vigilance', source.traits)
        creature = t.add(1, 'unit', 3, 3)
        self.assertTrue(creature.tapped)
        self.assertEqual(len(self.vampires(t)), 0)
        self.assertTrue(any(e['event'] == 'opponent_tap' for e in t.log))

    def test_artifact_and_haste_create_lifelink_tokens(self):
        t, _ = self.setup_conqueror()
        t.add(1, 'mana_rock')
        t.add(2, 'unit', 3, 3, ('haste',))
        vampires = self.vampires(t)
        self.assertEqual(len(vampires), 2)
        self.assertTrue(all('lifelink' in x.traits and 'white' in x.traits
                            and x.power == x.tough == 1 for x in vampires))

    def test_already_tapped_and_nonqualifying_do_not_trigger(self):
        t, _ = self.setup_conqueror()
        t.add(1, 'engine')
        before = len(self.vampires(t))
        with t.event_batch():
            # Represent a permanent that enters tapped.
            piece = t.add(1, 'land')
            piece.card_types = {'artifact', 'land'}
            piece.tapped = True
            t.opponent_entered(piece, 1)
        self.assertEqual(len(self.vampires(t)), before)

    def test_permanent_tapped_before_resolution_creates_token(self):
        t, _ = self.setup_conqueror()
        with t.event_batch():
            creature = t.add(1, 'unit', 2, 2)
            creature.tapped = True
        self.assertEqual(len(self.vampires(t)), 1)

    def test_permanent_removed_before_resolution_creates_token(self):
        t, _ = self.setup_conqueror()
        with t.event_batch():
            creature = t.add(1, 'unit', 2, 2)
            t.remove(creature, 'exile', 'test', 0)
        self.assertEqual(len(self.vampires(t)), 1)

    def test_source_removed_after_trigger_still_resolves(self):
        t, source = self.setup_conqueror()
        with t.event_batch():
            t.add(1, 'mana_rock')
            t.remove(source, 'exile', 'test', 1)
        self.assertEqual(len(self.vampires(t)), 1)

    def test_delney_doubles_trigger(self):
        t, _ = self.setup_conqueror()
        permanent(t, 'Delney, Streetwise Lookout')
        creature = t.add(1, 'unit', 3, 3)
        self.assertTrue(creature.tapped)
        # First trigger taps the creature, the second cannot tap it again.
        self.assertEqual(len(self.vampires(t)), 1)

    def test_entry_uses_final_represented_types(self):
        t, _ = self.setup_conqueror()
        for _ in range(12):
            before = sum(e['event'] == 'trigger_queued' and
                         e.get('ability') == 'Charismatic Conqueror' for e in t.log)
            piece = t.add(2, 'engine')
            after = sum(e['event'] == 'trigger_queued' and
                        e.get('ability') == 'Charismatic Conqueror' for e in t.log)
            self.assertEqual(after - before, int(bool({'artifact', 'creature'} & piece.card_types)))

    def test_phased_permanent_cannot_be_tapped_on_resolution(self):
        t, _ = self.setup_conqueror()
        with t.event_batch():
            creature = t.add(1, 'unit', 2, 2)
            creature.phased = True
        self.assertFalse(creature.tapped)
        self.assertEqual(len(self.vampires(t)), 1)

    def test_own_permanents_do_not_trigger(self):
        t, _ = self.setup_conqueror()
        t.token('Soldier', 1, 1)
        t.treasure()
        self.assertEqual(len(self.vampires(t)), 0)
