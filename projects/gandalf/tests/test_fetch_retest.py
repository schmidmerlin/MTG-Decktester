import unittest
from collections import Counter
from projects.gandalf.run_fetch_retest import FETCHES,CUTS,metrics
from projects.gandalf.run_alpha_randomswap import spec
from projects.gandalf.run_fastland_swaps import replace,paired
from projects.gandalf.mana import FETCH,TYPES,fetch_targets

class FetchRetestTests(unittest.TestCase):
    def test_all_candidates_legal_and_hall_preserved(self):
        deck,_,lands,_,cuts=spec()
        self.assertTrue(set(FETCHES)<=set(lands))
        for cut in CUTS:
            self.assertIn(cut,cuts)
            for fetch in FETCHES:
                d=replace(deck,[(cut,fetch)])
                self.assertIn('Hall of Echoes',d)
                self.assertEqual(len(d),99)
    def test_fetch_equivalences(self):
        deck,*_=spec()
        for a,b in [('Polluted Delta','Misty Rainforest'),
                    ('Bloodstained Mire','Wooded Foothills'),('Marsh Flats','Windswept Heath')]:
            self.assertEqual(set(fetch_targets(a,deck)),set(fetch_targets(b,deck)))
    def test_metrics_only_for_present_cards(self):
        arms={'a':[dict(outcome='win',drawn=['Island'],played=['Island'],t4=['Island'])],
              'b':[dict(outcome='loss',drawn=[],played=[],t4=[])]}
        s=metrics(arms,{'a':['Island'],'b':['Mountain']},['Island','Mountain','Gandalf, Party Guest'])
        self.assertEqual(s['Island']['overall']['n'],1)
        self.assertEqual(s['Island']['drawn']['w'],1)
        self.assertEqual(s['Mountain']['drawn']['n'],0)
