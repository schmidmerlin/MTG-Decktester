"""Whitelist checks through the active Zurgo tutor pilot."""
import unittest
import csv
from pathlib import Path
from projects.zurgo.tutor_review_tests import table_t
from projects.zurgo.tutor_targets import TUTOR_TARGETS, RAMP
from projects.zurgo.sideboard_path_tests import mana

ARABELLA = 'Arabella, Abandoned Doll'
EXCLUDED = ('Anim Pakal, Thousandth Moon', 'Phyrexian Altar', 'Sol Ring', 'Blood Artist')


class TutorTargetsTests(unittest.TestCase):
    def test_review_snapshot_matches_whitelist(self):
        path = Path(__file__).with_name('tutor_target_review.csv')
        with path.open() as f:
            rows = list(csv.DictReader(f))
        kept = {r['card'] for r in rows if r['decision'].startswith('keep')}
        self.assertEqual(TUTOR_TARGETS, kept)
        for row in rows:
            if row['decision'] == 'keep':
                self.assertGreaterEqual(int(row['played_n']), 20)
                self.assertGreaterEqual(int(row['played_wins']) / int(row['played_n']), .4)

    def test_only_whitelisted_and_legal_targets(self):
        t = table_t('Demonic Tutor', ARABELLA, *EXCLUDED, 'Mountain')
        t.library = [n+'#1' for n in (ARABELLA, *EXCLUDED, 'Mountain')]
        for tutor in ('Demonic Tutor', 'Vampiric Tutor', 'Diabolic Intent',
                      'Gamble', 'Imperial Seal', 'Enlightened Tutor'):
            self.assertEqual(t.tutor_candidates(tutor), [ARABELLA+'#1'])
        self.assertFalse(TUTOR_TARGETS & RAMP)
        self.assertFalse(TUTOR_TARGETS.intersection(EXCLUDED))
        self.assertNotIn("Dawn's Truce", TUTOR_TARGETS)
        self.assertNotIn('Goblin Bombardment', TUTOR_TARGETS)

    def test_no_fallback_to_unlisted_card(self):
        t = table_t('Demonic Tutor', *EXCLUDED)
        mana(t)
        t.hand = ['Demonic Tutor#1']
        t.library = [n+'#1' for n in EXCLUDED]
        self.assertIsNone(t.tutor_choice('Demonic Tutor'))
        self.assertFalse(t.should_tutor('Demonic Tutor'))
        self.assertFalse(t.allow_main_cast('Demonic Tutor'))
        t.zones.move(t.cmd, 'exile')
        t.play_main(False)
        self.assertFalse(any(e['event']=='cast' and e.get('card')=='Demonic Tutor#1'
                             for e in t.log))

    def test_arabella_resolves_in_game(self):
        t = table_t('Demonic Tutor', ARABELLA, *EXCLUDED)
        mana(t)
        t.hand = ['Demonic Tutor#1']
        t.library = [n+'#1' for n in EXCLUDED] + [ARABELLA+'#1']
        self.assertTrue(t.cast_action('Demonic Tutor#1'))
        self.assertIn(ARABELLA+'#1', t.hand)
        self.assertTrue(any(e['event']=='search' and e.get('card')==ARABELLA+'#1'
                            for e in t.log))


if __name__ == '__main__':
    unittest.main()
