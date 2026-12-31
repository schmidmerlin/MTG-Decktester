"""Deterministic game-path tests for the exploratory GC additions."""
import json
import unittest
from pathlib import Path

from projects.zurgo.gc_explore_rules import GcPilot
from projects.zurgo.review_adapter import submitted
from projects.zurgo.sideboard_preflight import load_pool
from projects.zurgo.playable_adapter import b4
from projects.zurgo.sideboard_path_tests import mana, permanent

POOL = Path(__file__).parent / 'experiments/b4-gc-explore/oracle.json'


def table(*names):
    data, zones = submitted()
    data.update(load_pool()[3])
    data.update(json.loads(POOL.read_text()))
    main = list(zones['Maindeck'])
    main[:len(names)] = names
    t = GcPilot(['pilot', 'board', 'control', 'board'], 710, b4.High.default_config())
    t.setup()
    t.prepare_sideboard(data, zones['Commander'] + main)
    t.hand = []
    t.active = 0
    t.phase = 'main'
    t.players[0].turns = 4
    for p in t.players[1:]:
        p.answers.clear()
    return t


class GcExploreTests(unittest.TestCase):
    def test_tithe_draws_and_payment(self):
        t = table('Smothering Tithe')
        permanent(t, 'Smothering Tithe')
        t.players[1].mana = 3
        before = len(t.permanents_named('@Treasure'))
        t.note('draw_resources', player=1, amount=2)
        self.assertEqual(len(t.permanents_named('@Treasure')), before + 2)
        t.players[2].mana = 5
        t.note('draw_resources', player=2, amount=1)
        self.assertEqual(t.players[2].mana, 3)
        self.assertEqual(len(t.permanents_named('@Treasure')), before + 2)
        t.note('draw_resources', player=0, amount=1)
        self.assertEqual(len(t.permanents_named('@Treasure')), before + 2)

    def test_tithe_normal_draw(self):
        t = table('Smothering Tithe')
        permanent(t, 'Smothering Tithe')
        before = len(t.permanents_named('@Treasure'))
        t.start(1)
        self.assertTrue(any(e['event'] == 'trigger_resolved' and
                            e.get('ability') == 'Smothering Tithe' for e in t.log))
        self.assertGreaterEqual(len(t.permanents_named('@Treasure')), before)

    def test_breach_escapes_and_sacrifices(self):
        t = table('Underworld Breach', 'Blood Artist', 'Smothering Tithe')
        permanent(t, 'Underworld Breach')
        mana(t)
        key = 'Blood Artist#1'
        t.zones.move(key, 'graveyard')
        fodder = [k for k in t.cards if k != key and t.cards[k]['kind'] == 'land'][:3]
        for k in fodder:
            t.zones.move(k, 'graveyard')
        t.play_main(False)
        self.assertTrue(any(e['event'] == 'escape_cast' and e.get('card') == key for e in t.log))
        self.assertTrue(all(t.zones.locations[k] == 'exile' for k in fodder))
        t.finish()
        self.assertEqual(t.zones.locations['Underworld Breach#1'], 'graveyard')

    def test_breach_requires_three_other_cards(self):
        t = table('Underworld Breach', 'Dark Ritual')
        permanent(t, 'Underworld Breach')
        t.zones.move('Dark Ritual#1', 'graveyard')
        self.assertEqual(t.breach_fodder('Dark Ritual#1'), [])
        t.play_main(False)
        self.assertEqual(t.zones.locations['Dark Ritual#1'], 'graveyard')

    def test_tutor_selects_draw_when_hand_empty(self):
        t = table('Demonic Tutor')
        mana(t)
        t.library = ['Skullclamp#1', 'Hero of Bladehold#1']
        t.hand = ['Demonic Tutor#1']
        self.assertTrue(t.cast_action('Demonic Tutor#1'))
        self.assertIn('Skullclamp#1', t.hand)
        self.assertTrue(any(e['event'] == 'tutor_decision' for e in t.log))

    def test_tutor_prefers_protection_on_wide_board(self):
        t = table('Vampiric Tutor')
        for _ in range(7):
            t.token('Soldier', 1, 1)
        t.library = ["Teferi's Protection#1", 'Hero of Bladehold#1']
        self.assertEqual(t.tutor_choice('Vampiric Tutor'), "Teferi's Protection#1")
        mana(t)
        t.hand = ['Vampiric Tutor#1']
        self.assertTrue(t.cast_action('Vampiric Tutor#1'))
        self.assertEqual(t.library[-1], "Teferi's Protection#1")

    def test_tutor_respects_land_shortage(self):
        t = table('Demonic Tutor')
        t.library = ['Mountain#1', 'Hero of Bladehold#1']
        self.assertEqual(t.tutor_choice('Demonic Tutor'), 'Mountain#1')
