import unittest
from projects.zurgo.gc_black_rules import BlackTutorPilot, imperial_data
from projects.zurgo.gc_explore_tests import POOL
from projects.zurgo.review_adapter import submitted
from projects.zurgo.sideboard_preflight import load_pool
from projects.zurgo.sideboard_path_tests import mana
from projects.zurgo.playable_adapter import b4
import json


class BlackTutorTests(unittest.TestCase):
    def test_imperial_cast_searches_top_and_loses_life(self):
        data, zones = submitted()
        data.update(load_pool()[3])
        data.update(json.loads(POOL.read_text()))
        data['Imperial Seal'] = imperial_data()
        main = list(zones['Maindeck'])
        main[0] = 'Imperial Seal'
        main[1] = 'Blade Historian'
        t = BlackTutorPilot(['pilot','board','control','board'], 710, b4.High.default_config())
        t.setup()
        t.prepare_sideboard(data, zones['Commander'] + main)
        t.active, t.phase = 0, 'main'
        t.hand = ['Imperial Seal#1']
        t.library = ['Skullclamp#1', 'Blade Historian#1']
        for p in t.players[1:]:
            p.answers.clear()
        mana(t)
        life = t.players[0].life
        self.assertTrue(t.cast_action('Imperial Seal#1'))
        self.assertEqual(t.players[0].life, life-2)
        self.assertNotIn(t.library[-1], t.hand)
        self.assertTrue(any(e['event']=='search' and e.get('source')=='Imperial Seal' for e in t.log))
        self.assertEqual(t.zones.locations['Imperial Seal#1'], 'graveyard')
        self.assertTrue(any(e['event']=='tutor_decision' and e.get('source')=='Imperial Seal'
                            for e in t.log))
