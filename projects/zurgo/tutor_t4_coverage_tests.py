"""Deterministic planning checks. No statistical games are started."""
import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from projects.zurgo import run_tutor_t4_coverage as run


class CoverageTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        run.init()

    def test_plan_rejects_land_and_duplicate_cuts(self):
        with self.assertRaises(ValueError):
            run.build(dict(tutors=['Demonic Tutor'], cuts=['Mountain']))
        with self.assertRaises(ValueError):
            run.build(dict(tutors=['Demonic Tutor'], cuts=['Dark Ritual', 'Dark Ritual']))

    def test_plan_uses_same_balanced_cut_sequence(self):
        cfg=dict(tutors=['Demonic Tutor','Vampiric Tutor'],
                 cuts=['Dark Ritual','Untimely Malfunction'])
        deck, cuts=run.build(cfg)
        self.assertEqual(len(deck),99)
        self.assertEqual(cuts,run.build(cfg)[1])
        self.assertTrue(all(set(cuts[i:i+2])==set(cfg['cuts'])
                            for i in range(0,len(cuts),2)))

    def test_stops_on_t4_coverage_not_wins(self):
        def fake(name,i,cut,deck):
            return dict(index=i,cut=cut,outcome='loss',t4=[name] if i%2==0 else [])
        with tempfile.TemporaryDirectory() as tmp, patch.object(run,'play',side_effect=fake):
            result=run.execute_arm('Demonic Tutor',[],['Dark Ritual']*run.CAP,Path(tmp))
            self.assertEqual(result['t4_n'],50)
            self.assertEqual(result['valid'],99)
            self.assertTrue(result['target_met'])


if __name__=='__main__':
    unittest.main()
