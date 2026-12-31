"""Game-path checks for tutor payment and subsequent play planning."""
import unittest
from projects.zurgo.tutor_review_tests import table_t, INTENT
from projects.zurgo.sideboard_path_tests import mana


def available_mana(t, colors):
    mana(t)
    for land in t.lands():
        land.tapped = True
    for color in colors:
        land = next(l for l in t.lands() if l.tapped and t.name(l) == color)
        land.tapped = False
    t.floating.clear()
    t.sync_mana()


class TutorPlanningTests(unittest.TestCase):
    def test_tutor_does_not_spend_same_mana_twice(self):
        t = table_t('Demonic Tutor', 'Blood Artist')
        available_mana(t, ['Swamp', 'Plains', 'Mountain'])
        t.hand = ['Demonic Tutor#1']
        t.library = ['Blood Artist#1']
        taps = [p.tapped for p in t.players[0].board]
        plan = t.planned_tutor('Demonic Tutor')
        self.assertEqual(plan['horizon'], 'next_turn')
        self.assertEqual(taps, [p.tapped for p in t.players[0].board])
        self.assertTrue(t.cast_action('Demonic Tutor#1'))
        self.assertIn('Blood Artist#1', t.hand)
        self.assertFalse(t.cast_action('Blood Artist#1'))

    def test_immediate_target_can_be_cast_after_tutor(self):
        t = table_t('Demonic Tutor', 'Blood Artist')
        available_mana(t, ['Swamp', 'Swamp', 'Plains', 'Mountain'])
        t.hand = ['Demonic Tutor#1']
        t.library = ['Blood Artist#1']
        self.assertEqual(t.planned_tutor('Demonic Tutor')['horizon'], 'now')
        self.assertTrue(t.cast_action('Demonic Tutor#1'))
        self.assertTrue(t.cast_action('Blood Artist#1'))

    def test_play_existing_development_before_redundant_tutor(self):
        t = table_t('Demonic Tutor', 'Adeline, Resplendent Cathar',
                    'Anim Pakal, Thousandth Moon')
        mana(t)
        t.hand = ['Demonic Tutor#1', 'Adeline, Resplendent Cathar#1']
        t.library = ['Anim Pakal, Thousandth Moon#1']
        self.assertFalse(t.should_tutor('Demonic Tutor'))
        t.zones.move(t.cmd, 'exile')
        t.play_main(False)
        casts = [e.get('card') for e in t.log if e['event'] == 'cast']
        self.assertIn('Adeline, Resplendent Cathar#1', casts)
        if 'Demonic Tutor#1' in casts:
            self.assertLess(casts.index('Adeline, Resplendent Cathar#1'),
                            casts.index('Demonic Tutor#1'))

    def test_resolved_tutor_target_gets_play_priority(self):
        t = table_t('Demonic Tutor', 'Blood Artist', 'Adeline, Resplendent Cathar')
        mana(t)
        t.zones.move(t.cmd, 'exile')
        t.hand = ['Demonic Tutor#1', 'Adeline, Resplendent Cathar#1']
        t.library = ['Blood Artist#1']
        self.assertTrue(t.cast_action('Demonic Tutor#1'))
        self.assertEqual(t.planned_tutor_target, 'Blood Artist#1')
        t.play_main(False)
        casts = [e.get('card') for e in t.log if e['event'] == 'cast']
        self.assertLess(casts.index('Blood Artist#1'),
                        casts.index('Adeline, Resplendent Cathar#1'))

    def test_topdeck_plans_next_turn_and_cannot_cast_immediately(self):
        t = table_t('Vampiric Tutor', 'Blood Artist')
        available_mana(t, ['Swamp', 'Mountain'])
        t.hand = ['Vampiric Tutor#1']
        t.library = ['Blood Artist#1']
        self.assertEqual(t.planned_tutor('Vampiric Tutor')['horizon'], 'next_turn')
        self.assertTrue(t.cast_action('Vampiric Tutor#1'))
        self.assertEqual(t.library[-1], 'Blood Artist#1')
        self.assertNotIn('Blood Artist#1', t.hand)

    def test_intent_needs_sacrifice_and_gamble_needs_discard_buffer(self):
        t = table_t(INTENT, 'Blood Artist', 'Gamble')
        mana(t)
        t.hand = [INTENT+'#1']
        t.library = ['Blood Artist#1']
        self.assertFalse(t.should_tutor(INTENT))
        t.hand = ['Gamble#1']
        self.assertFalse(t.should_tutor('Gamble'))


if __name__ == '__main__':
    unittest.main()
