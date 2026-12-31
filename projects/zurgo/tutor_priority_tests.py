"""Scenario checks for the active tutor priority policy."""
import unittest
from projects.zurgo.tutor_review_tests import table_t
from projects.zurgo.sideboard_path_tests import mana


class TutorPriorityTests(unittest.TestCase):
    def test_develop_when_board_is_empty(self):
        t = table_t('Demonic Tutor', 'Arabella, Abandoned Doll', 'Aurelia, the Warleader')
        mana(t)
        t.library = ['Arabella, Abandoned Doll#1', 'Aurelia, the Warleader#1']
        self.assertEqual(t.tutor_choice('Demonic Tutor'), 'Arabella, Abandoned Doll#1')

    def test_finish_with_attack_base(self):
        t = table_t('Demonic Tutor', 'Arabella, Abandoned Doll', 'Blade Historian')
        mana(t)
        for _ in range(3):
            t.token('Soldier', 2, 2)
        t.library = ['Arabella, Abandoned Doll#1', 'Blade Historian#1']
        self.assertEqual(t.tutor_choice('Demonic Tutor'), 'Blade Historian#1')

    def test_held_development_reduces_arabella_priority(self):
        t = table_t('Demonic Tutor', 'Arabella, Abandoned Doll', 'Adeline, Resplendent Cathar')
        mana(t)
        t.library = ['Arabella, Abandoned Doll#1']
        before = t.tutor_score(t.library[0], 'Demonic Tutor')
        t.hand = ['Adeline, Resplendent Cathar#1']
        self.assertLess(t.tutor_score(t.library[0], 'Demonic Tutor'), before)

    def test_removal_needs_a_visible_legal_threat(self):
        t = table_t('Demonic Tutor', 'Anguished Unmaking', 'Arabella, Abandoned Doll')
        mana(t)
        t.library = ['Anguished Unmaking#1', 'Arabella, Abandoned Doll#1']
        before = t.tutor_score(t.library[0], 'Demonic Tutor')
        t.add(1, 'engine', 4, 4)
        self.assertGreater(t.tutor_score(t.library[0], 'Demonic Tutor'), before)

    def test_hold_tutor_without_useful_target(self):
        t = table_t('Demonic Tutor', 'Flawless Maneuver')
        mana(t)
        t.hand = ['Demonic Tutor#1']
        t.library = ['Flawless Maneuver#1']
        self.assertFalse(t.should_tutor('Demonic Tutor'))
        self.assertFalse(t.allow_main_cast('Demonic Tutor'))

    def test_protection_improves_with_zurgo(self):
        t = table_t('Demonic Tutor', 'Flawless Maneuver')
        mana(t)
        t.library = ['Flawless Maneuver#1']
        before = t.tutor_score(t.library[0], 'Demonic Tutor')
        self.assertTrue(t.cast_action(t.cmd))
        self.assertGreater(t.tutor_score(t.library[0], 'Demonic Tutor'), before)

    def test_free_protection_can_be_reserved_without_mana(self):
        t = table_t('Demonic Tutor', 'Flawless Maneuver')
        mana(t)
        self.assertTrue(t.cast_action(t.cmd))
        t.zones.move('Demonic Tutor#1', 'stack')
        for land in t.lands():
            land.tapped = True
        t.floating.clear()
        t.sync_mana()
        t.library = ['Flawless Maneuver#1']
        self.assertEqual(t.planned_tutor('Demonic Tutor')['horizon'], 'reserve')


if __name__ == '__main__':
    unittest.main()
