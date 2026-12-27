import unittest
import run_accepted_exploratory as accepted

class AcceptedPoolTests(unittest.TestCase):
    def test_pool(self):
        self.assertEqual(len(accepted.names),82)
        self.assertEqual(len(accepted.names),len(set(accepted.names)))
        self.assertIn("Mox Amber",accepted.names)
        self.assertNotIn("Humility",accepted.names)
        self.assertIn("Spellseeker",accepted.names)
    def test_selection(self):
        main=accepted.base.engine.original_main
        vs=list(accepted.base.sample_variants(main,accepted.names,8,120,20261227))
        self.assertEqual(len(vs),120)
        for v in vs:
            deck=(set(main)-set(v['removed']))|set(v['added'])
            self.assertEqual(len(deck),99)
            self.assertEqual(sum(map(accepted.base.is_land,deck)),36)
    def test_no_metadata_only_readiness(self):
        self.assertIn('Katilda, Dawnhart Prime',accepted.validate()['missing'])

if __name__=='__main__':unittest.main()
