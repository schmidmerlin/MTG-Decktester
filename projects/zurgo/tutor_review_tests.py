import unittest
from projects.zurgo.gc_explore_tests import table, mana, permanent
from projects.zurgo.tutor_review_rules import TutorPilot, INTENT, intent_data
from projects.zurgo.review_adapter import submitted
from projects.zurgo.sideboard_preflight import load_pool
from projects.zurgo.playable_adapter import b4
from projects.zurgo.gc_explore_tests import POOL
import json


def table_t(*names):
    data, zones = submitted()
    data.update(load_pool()[3])
    data.update(json.loads(POOL.read_text()))
    data[INTENT] = intent_data()
    main = list(zones['Maindeck'])
    main[:len(names)] = names
    t = TutorPilot(['pilot','board','control','board'], 900, b4.High.default_config())
    t.setup()
    t.prepare_sideboard(data, zones['Commander'] + main)
    t.hand = []
    t.active = 0
    t.phase = 'main'
    t.players[0].turns = 4
    for p in t.players[1:]:
        p.answers.clear()
    return t


class TutorReviewTests(unittest.TestCase):
    def test_intent_requires_creature_and_pays_before_resolution(self):
        t = table_t(INTENT, "Arabella, Abandoned Doll")
        mana(t)
        t.hand = [INTENT+'#1']
        self.assertFalse(t.cast_action(INTENT+'#1'))
        victim = t.token('Soldier', 1, 1)[0]
        t.library = ['Arabella, Abandoned Doll#1']
        self.assertTrue(t.cast_action(INTENT+'#1'))
        self.assertIn('Arabella, Abandoned Doll#1', t.hand)
        self.assertNotIn(victim, t.units(0))
        events = [e['event'] for e in t.log]
        self.assertLess(events.index('cast'), events.index('search'))

    def test_intent_no_mana_does_not_sacrifice(self):
        t = table_t(INTENT, "Arabella, Abandoned Doll")
        victim = t.token('Soldier', 1, 1)[0]
        t.hand = [INTENT+'#1']
        self.assertFalse(t.cast_action(INTENT+'#1'))
        self.assertIn(victim, t.units(0))

    def test_clamp_not_default_and_context_changes_choice(self):
        t = table_t('Demonic Tutor', 'Skullclamp', 'Arabella, Abandoned Doll', 'Karlach, Fury of Avernus')
        mana(t)
        t.library = ['Skullclamp#1','Arabella, Abandoned Doll#1','Karlach, Fury of Avernus#1']
        self.assertNotEqual(t.tutor_choice('Demonic Tutor'), 'Skullclamp#1')
        for _ in range(4):
            t.token('Soldier', 1, 1)
        self.assertEqual(t.tutor_choice('Demonic Tutor'), 'Karlach, Fury of Avernus#1')

    def test_enlightened_only_legal_types_and_vampiric_top(self):
        t = table_t('Vampiric Tutor', 'Arabella, Abandoned Doll', 'Skullclamp')
        t.library = ['Arabella, Abandoned Doll#1','Skullclamp#1']
        self.assertEqual(t.tutor_candidates('Enlightened Tutor'), ['Arabella, Abandoned Doll#1'])
        mana(t)
        t.hand = ['Vampiric Tutor#1']
        life = t.players[0].life
        self.assertTrue(t.cast_action('Vampiric Tutor#1'))
        self.assertEqual(t.players[0].life, life-2)
        self.assertIn(t.library[-1], ['Arabella, Abandoned Doll#1','Skullclamp#1'])

    def test_gamble_discards_after_search(self):
        t = table_t('Gamble', 'Arabella, Abandoned Doll')
        mana(t)
        t.library = ['Arabella, Abandoned Doll#1']
        t.hand = ['Gamble#1']
        self.assertTrue(t.cast_action('Gamble#1'))
        self.assertNotIn('Arabella, Abandoned Doll#1', t.hand)

    def test_top_search_counts_only_as_tutor_draw(self):
        from projects.zurgo.run_b3_presence import summarize
        t = table_t('Vampiric Tutor', 'Arabella, Abandoned Doll')
        mana(t)
        t.library = ['Arabella, Abandoned Doll#1']
        t.hand = ['Vampiric Tutor#1']
        self.assertTrue(t.cast_action('Vampiric Tutor#1'))
        t.draw('turn')
        result = summarize(dict(events=t.log, seat=0, outcome='win'))
        self.assertIn('Arabella, Abandoned Doll', result['tutored'])
        self.assertNotIn('Arabella, Abandoned Doll', result['drawn'])
        self.assertNotIn('Arabella, Abandoned Doll', result['drawn_natural'])

class TutorBoardMetricTests(unittest.TestCase):
    def test_direct_board_tutor_is_played_without_draw(self):
        from projects.zurgo.run_b3_presence import summarize
        t = table_t('Arabella, Abandoned Doll')
        t.library = ['Arabella, Abandoned Doll#1']
        permanent = t.put_tutored_on_battlefield('Arabella, Abandoned Doll#1', 'Board tutor')
        self.assertIsNotNone(permanent)
        result = summarize(dict(events=list(t.log), seat=0, outcome='win'))
        self.assertIn('Arabella, Abandoned Doll', result['played'])
        self.assertNotIn('Arabella, Abandoned Doll', result['drawn'])
        self.assertNotIn('Arabella, Abandoned Doll', result['tutored'])
        self.assertEqual(result['tutor_board_access'][0]['source'], 'Board tutor')

class TutorGameStateTests(unittest.TestCase):
    def test_develop_before_finisher(self):
        t = table_t('Demonic Tutor', 'Arabella, Abandoned Doll', 'Blade Historian')
        mana(t)
        t.library = ['Arabella, Abandoned Doll#1', 'Blade Historian#1']
        self.assertEqual(t.tutor_choice('Demonic Tutor'), 'Arabella, Abandoned Doll#1')

    def test_hand_proactive_enables_finisher(self):
        t = table_t('Demonic Tutor', 'Arabella, Abandoned Doll',
                    'Blade Historian', 'Anim Pakal, Thousandth Moon')
        mana(t)
        for _ in range(3):
            t.token('Soldier', 1, 1)
        t.hand = ['Arabella, Abandoned Doll#1']
        t.library = ['Blade Historian#1', 'Anim Pakal, Thousandth Moon#1']
        self.assertEqual(t.tutor_choice('Demonic Tutor'), 'Blade Historian#1')

    def test_zurgo_does_not_override_whitelist_for_sacrifice_outlet(self):
        t = table_t('Demonic Tutor', 'Viscera Seer', 'Blade Historian')
        mana(t)
        self.assertTrue(t.cast_action(t.cmd))
        t.token('Warrior', 1, 1)
        t.library = ['Viscera Seer#1', 'Blade Historian#1']
        self.assertEqual(t.tutor_choice('Demonic Tutor'), 'Blade Historian#1')

    def test_wide_zurgo_board_values_free_protection(self):
        t = table_t('Demonic Tutor', 'Flawless Maneuver', 'Blade Historian')
        mana(t)
        before = t.tutor_score('Flawless Maneuver#1', 'Demonic Tutor')
        self.assertTrue(t.cast_action(t.cmd))
        for _ in range(3):
            t.token('Warrior', 1, 1)
        t.library = ['Flawless Maneuver#1', 'Blade Historian#1']
        # Protection improves with a valuable commander, while a finisher
        # remains the stronger default on a wide board without a threat.
        t.token('Warrior', 1, 1)
        self.assertGreater(t.tutor_score('Flawless Maneuver#1', 'Demonic Tutor'), before)
        self.assertGreater(t.tutor_score('Blade Historian#1', 'Demonic Tutor'),
                           t.tutor_score('Flawless Maneuver#1', 'Demonic Tutor'))
