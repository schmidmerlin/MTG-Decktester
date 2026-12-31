import json
import unittest
from projects.gandalf.cut_protection import POLICY, build_policy, eligible_cuts
from projects.gandalf.run_fixed_baseline import reference


class CutProtectionTests(unittest.TestCase):
    def test_policy_reproducible(self):
        self.assertEqual(json.loads(POLICY.read_text()), build_policy())

    def test_protected_and_explicit_cuts(self):
        policy=json.loads(POLICY.read_text())['protected']
        cuts=eligible_cuts(reference())
        self.assertFalse(set(cuts) & set(policy))
        for n in ('Deflecting Swat','Talrand, Sky Summoner','Talisman of Creativity',
                  'Jeskai Ascendancy','Path to Exile'):
            self.assertIn(n,policy)
        self.assertIn("Urza's Ruinous Blast",cuts)
        self.assertIn('Relic of Legends',cuts)
        self.assertIn('Fellwar Stone',cuts)
        self.assertIn('Mana Sculpt',cuts)
        self.assertNotIn('Archmage Emeritus',cuts)
        self.assertNotIn('Island',cuts)
        self.assertNotIn('Sink into Stupor',cuts)
