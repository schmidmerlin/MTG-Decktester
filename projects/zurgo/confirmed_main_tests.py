"""Regression checks for the confirmed Zurgo main and its live pilot."""
import json
import unittest
from collections import Counter
from pathlib import Path

from projects.zurgo import run_current_main_n500 as base
from projects.zurgo.new_combat_rules import NewCombatPilot
from projects.zurgo.sideboard_path_tests import mana

HERE=Path(__file__).parent


class ConfirmedMainTests(unittest.TestCase):
    def test_confirmed_cards_cast_and_use_live_paths(self):
        base.init()
        engine=base.gc.engine
        cfg=json.loads((HERE/'current_main.json').read_text())
        deck=cfg['maindeck']
        self.assertEqual(base.sha(deck),cfg['deck_sha256'])
        self.assertEqual(len(deck),99)
        for name,count in Counter(deck).items():
            if count>1:
                self.assertIn('Basic Land',engine.DATA[name]['type_line'])
        for name in ('Winota, Joiner of Forces','Ranger-Captain of Eos'):
            self.assertIn(name,deck)
        for name in ('Skullclamp',"Teferi's Protection"):
            self.assertNotIn(name,deck)
        t=NewCombatPilot(['pilot','board','control','board'],712,engine.b4.High.default_config())
        t.setup()
        t.prepare_sideboard(engine.DATA,[engine.COMMANDER,*deck])
        t.hand=[]
        t.active=0
        t.phase='main'
        t.players[0].turns=4
        for p in t.players[1:]:
            p.answers.clear()
        mana(t)
        for name in ('Winota, Joiner of Forces','Ranger-Captain of Eos'):
            key=name+'#1'
            t.hand.append(key)
            self.assertTrue(t.cast_action(key))
            self.assertTrue(t.permanents_named(name))


if __name__=='__main__':
    unittest.main()
