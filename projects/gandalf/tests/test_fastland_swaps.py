import unittest
from projects.gandalf.run_fastland_swaps import paired, replace, spec

class FastlandTests(unittest.TestCase):
    def test_hall_protected(self):
        deck,*_=spec()
        d=replace(deck,[('Three Tree City','Seachrome Coast')])
        self.assertIn('Hall of Echoes',d)
        self.assertNotIn('Three Tree City',d)
        self.assertEqual(len(d),99)
    def test_pairing_excludes_limits_and_tracks_discordance(self):
        def row(i,o):return dict(seed=i,seat=0,outcome=o)
        r=paired([row(1,'loss'),row(2,'win'),row(3,'limit')],
                 [row(1,'win'),row(2,'win'),row(3,'win')])
        self.assertEqual(r['valid_pairs'],2)
        self.assertEqual(r['variant_only_wins'],1)
        self.assertEqual(r['delta_pp'],50)
    def test_small_negative_is_inconclusive(self):
        a=[dict(seed=i,seat=0,outcome='win' if i<10 else 'loss') for i in range(100)]
        b=[dict(x) for x in a];b[0]['outcome']='loss'
        self.assertEqual(paired(a,b)['decision'],'inconclusive')
