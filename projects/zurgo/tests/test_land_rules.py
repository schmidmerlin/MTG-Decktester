import sys
import unittest
from pathlib import Path
ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / 'baseline_v06/engine'))
from mardu_land_rules import LandContext, mana_options, entry, fetch_targets


class LandTests(unittest.TestCase):
    def test_fetch_typed_nonbasics(self):
        self.assertEqual(fetch_targets('Arid Mesa', ['Blood Crypt','Godless Shrine',
            'Command Tower','Swamp','Savai Triome']), ['Blood Crypt','Godless Shrine','Savai Triome'])

    def test_verge_requires_actual_type(self):
        self.assertEqual(mana_options('Blazemire Verge', LandContext(('Command Tower',))), set('B'))
        self.assertEqual(mana_options('Blazemire Verge', LandContext(('Blood Crypt',))), set('BR'))
        self.assertEqual(mana_options('Bleachbone Verge', LandContext(('Savai Triome',))), set('BW'))
        self.assertEqual(mana_options('Sunbillow Verge', LandContext(('Godless Shrine',))), set('WR'))

    def test_entry_conditions(self):
        self.assertEqual(entry('Arena of Glory', LandContext(('Blood Crypt',))), (False, 0))
        self.assertEqual(entry('Arena of Glory', LandContext(('Command Tower',))), (True, 0))
        self.assertEqual(entry('Luxury Suite', LandContext(opponents=1)), (True, 0))
        self.assertEqual(entry('Minas Tirith', LandContext(legendary_creature=True)), (False, 0))

    def test_shock_and_mdfc_choices(self):
        self.assertEqual(entry('Blood Crypt', LandContext(), pay_life=True), (False, 2))
        self.assertEqual(entry('Blood Crypt', LandContext()), (True, 0))
        self.assertEqual(entry('Fell Mire', LandContext(), pay_life=True), (False, 3))
        self.assertEqual(entry('Malakir Mire', LandContext(), pay_life=True), (True, 0))

    def test_dynamic_sources(self):
        ctx = LandContext(opponent_land_colors=frozenset('UG'), other_land_mana=frozenset('CR'))
        self.assertEqual(mana_options('Exotic Orchard', ctx), set('UG'))
        self.assertEqual(mana_options('Reflecting Pool', ctx), set('CR'))

if __name__ == '__main__': unittest.main()
