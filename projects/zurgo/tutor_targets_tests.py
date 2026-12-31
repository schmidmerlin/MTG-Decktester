"""Whitelist checks through the active Zurgo tutor pilot."""
import unittest
from projects.zurgo.tutor_review_tests import table_t
from projects.zurgo.tutor_targets import TUTOR_TARGETS, PROACTIVE, OUTLETS
from projects.zurgo.sideboard_path_tests import mana

ARABELLA = 'Arabella, Abandoned Doll'
ALTAR = 'Phyrexian Altar'
ANIM = 'Anim Pakal, Thousandth Moon'


class TutorTargetsTests(unittest.TestCase):
    def test_only_whitelisted_and_legal_targets(self):
        t = table_t('Demonic Tutor', ARABELLA, ALTAR, ANIM, 'Mountain')
        t.library = [n+'#1' for n in (ARABELLA, ALTAR, ANIM, 'Mountain')]
        for tutor in ('Demonic Tutor', 'Vampiric Tutor', 'Diabolic Intent',
                      'Gamble', 'Imperial Seal'):
            self.assertEqual(set(t.tutor_candidates(tutor)), {ARABELLA+'#1', ALTAR+'#1'})
        self.assertEqual(set(t.tutor_candidates('Enlightened Tutor')),
                         {ARABELLA+'#1', ALTAR+'#1'})
        self.assertIn(ARABELLA, PROACTIVE)
        self.assertIn(ALTAR, OUTLETS)
        self.assertNotIn(ANIM, TUTOR_TARGETS)

    def test_no_fallback_to_unlisted_card(self):
        t = table_t('Demonic Tutor', ANIM)
        mana(t)
        t.hand = ['Demonic Tutor#1']
        t.library = [ANIM+'#1']
        self.assertIsNone(t.tutor_choice('Demonic Tutor'))
        self.assertFalse(t.should_tutor('Demonic Tutor'))
        self.assertFalse(t.allow_main_cast('Demonic Tutor'))
        t.zones.move(t.cmd, 'exile')
        t.play_main(False)
        self.assertFalse(any(e['event']=='cast' and e.get('card')=='Demonic Tutor#1'
                             for e in t.log))
        self.assertEqual(t.library, [ANIM+'#1'])

    def test_new_targets_resolve_in_game(self):
        for target in (ARABELLA, ALTAR):
            with self.subTest(target=target):
                t = table_t('Demonic Tutor', target, ANIM)
                mana(t)
                t.hand = ['Demonic Tutor#1']
                t.library = [ANIM+'#1', target+'#1']
                self.assertTrue(t.cast_action('Demonic Tutor#1'))
                self.assertIn(target+'#1', t.hand)
                self.assertNotIn(ANIM+'#1', t.hand)
                self.assertTrue(any(e['event']=='search' and e.get('card')==target+'#1'
                                    for e in t.log))


if __name__ == '__main__':
    unittest.main()
