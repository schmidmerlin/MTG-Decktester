"""Deterministic checks for both Witch Enchanter faces."""
import json
from pathlib import Path
import unittest

from .witch_enchanter_rules import WitchPilot, WITCH
from .review_adapter import submitted
from .sideboard_preflight import load_pool
from .playable_adapter import b4
from .sideboard_path_tests import mana

ORACLE = Path(__file__).parent / 'experiments/b4-witch-enchanter.json'


def table():
    data, zones = submitted()
    data.update(load_pool()[3])
    data.update(json.loads(ORACLE.read_text()))
    deck = list(zones['Maindeck'])
    deck[0] = WITCH
    t = WitchPilot(['pilot', 'board', 'control', 'board'], 710, b4.High.default_config())
    t.setup()
    t.prepare_sideboard(data, zones['Commander'] + deck)
    t.hand = []
    t.active, t.phase = 0, 'main'
    t.players[0].turns = 4
    return t


class WitchEnchanterTests(unittest.TestCase):
    def test_land_face_life_and_white(self):
        t = table()
        key = WITCH + '#1'
        before = t.players[0].life
        self.assertTrue(t.land_play(key))
        x = next(x for x in t.lands() if t.ids.get(x.uid) == key)
        self.assertFalse(x.tapped)
        self.assertEqual(t.players[0].life, before - 3)
        self.assertEqual(t.land_mana(x), ('W',))
        self.assertEqual(t.zones.locations[key], 'battlefield')

    def test_land_tapped_at_low_life(self):
        t = table()
        t.players[0].life = 7
        self.assertTrue(t.land_play(WITCH + '#1'))
        self.assertTrue(t.lands()[-1].tapped)
        self.assertEqual(t.players[0].life, 7)

    def test_cast_destroys_opponent_artifact(self):
        t = table()
        artifact = t.add(1, 'mana_rock')
        key = WITCH + '#1'
        t.hand.append(key)
        t.zones.move(key, 'hand')
        mana(t)
        self.assertTrue(t.cast_action(key))
        self.assertIsNone(t.owner(artifact))
        self.assertTrue(any(t.name(x) == WITCH for x in t.units(0)))

    def test_no_legal_target_still_enters(self):
        t = table()
        t.add(1, 'unit', 2, 2)
        key = WITCH + '#1'
        t.hand.append(key)
        t.zones.move(key, 'hand')
        mana(t)
        self.assertTrue(t.cast_action(key))
        self.assertTrue(any(t.name(x) == WITCH for x in t.units(0)))


if __name__ == '__main__':
    unittest.main()
