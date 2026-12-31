"""Focused Akroma checks through the Zurgo casting and combat path."""
import json
import unittest
from pathlib import Path
from projects.zurgo.review_adapter import submitted
from projects.zurgo.sideboard_preflight import load_pool
from projects.zurgo.tutor_review_rules import TutorPilot
from projects.zurgo.playable_adapter import b4
from projects.zurgo.full_tests import mana, permanent


def table():
    data,zones=submitted()
    data.update(load_pool()[3])
    data.update(json.loads((Path(__file__).parent/'non_gc_oracle.json').read_text()))
    deck=list(zones['Maindeck'])
    deck[0]="Akroma's Will"
    t=TutorPilot(['pilot','board','control','board'],710,b4.High.default_config())
    t.setup()
    t.prepare_sideboard(data,zones['Commander']+deck)
    t.active=0
    t.phase='main'
    t.hand=["Akroma's Will#1"]
    for p in t.players[1:]:p.answers.clear()
    mana(t,8)
    return t


class NonGcTests(unittest.TestCase):
    def test_akroma_both_requires_commander(self):
        t=table()
        u=t.token('Soldier',1,1)[0]
        self.assertFalse(t.cast_action(t.hand[0],mode='both'))
        permanent(t,'Zurgo Stormrender')
        self.assertTrue(t.cast_action(t.hand[0],mode='both'))
        self.assertTrue({'flying','vigilance','double','lifelink','indestructible',
                         'protection_colors'} <= set(u.traits))
        self.assertFalse(t.remove(u,'destroy','test',1))
        self.assertFalse(t.can_block(u,t.add(1,'unit',2,2,('red','flying'))))
        t.finish()
        self.assertNotIn('double',u.traits)

    def test_akroma_single_mode_without_commander(self):
        for mode,yes,no in [('combat','double','indestructible'),
                            ('protection','indestructible','double')]:
            with self.subTest(mode=mode):
                t=table()
                u=t.token('Soldier',1,1)[0]
                self.assertTrue(t.cast_action(t.hand[0],mode=mode))
                self.assertIn(yes,u.traits)
                self.assertNotIn(no,u.traits)
                self.assertEqual(t.zones.locations["Akroma's Will#1"],'graveyard')

    def test_boros_modes(self):
        from projects.zurgo.sideboard_path_tests import table as side_table, mana as side_mana
        for mode in ('damage','double','indestructible'):
            with self.subTest(mode=mode):
                t=side_table('Boros Charm', bracket='B4')
                side_mana(t)
                z=permanent(t,'Zurgo Stormrender')
                t.hand=['Boros Charm#1']
                life=t.players[1].life
                self.assertTrue(t.cast_action(t.hand[0],mode=mode,
                                               target=1 if mode=='damage' else z if mode=='double' else None))
                if mode=='damage':self.assertEqual(t.players[1].life,life-4)
                elif mode=='double':self.assertIn('double',z.traits)
                else:self.assertFalse(t.remove(z,'destroy','test',1))

    def test_yawgmoth_path(self):
        from projects.zurgo.integration_tests import InteractionTests
        InteractionTests().test_yawgmoth_and_proliferate()

    def test_boros_path(self):
        self.test_boros_modes()

    def test_altar_path(self):
        from projects.zurgo.review_tests import ReviewTests
        ReviewTests().test_sacrifice_outlet_and_death()

    def test_clever_path(self):
        from projects.zurgo.integration_tests import InteractionTests
        InteractionTests().test_boros_and_clever_protection_differ()

    def test_dolmen_path(self):
        from projects.zurgo.integration_tests import InteractionTests
        InteractionTests().test_static_keywords_and_equipment()

    def test_mayhem_path(self):
        from projects.zurgo.integration_tests import InteractionTests
        InteractionTests().test_token_entry_death_engines()

    def test_firebender_path(self):
        from projects.zurgo.integration_tests import InteractionTests
        InteractionTests().test_attack_multipliers_and_firebender()

    def test_sephiroth_path(self):
        from projects.zurgo.integration_tests import InteractionTests
        InteractionTests().test_sephiroth_four_deaths_transform()
