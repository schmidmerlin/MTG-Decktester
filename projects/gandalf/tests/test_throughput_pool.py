import json
import unittest
from projects.gandalf.throughput_pool import ACTIVE, qualify, active_pool


class ThroughputPoolTests(unittest.TestCase):
    def test_qualification_and_cutoff(self):
        q = qualify()
        self.assertEqual(q, json.loads(ACTIVE.read_text()))
        self.assertEqual(len(active_pool()), 15)
        self.assertEqual(len(q["temporarily_excluded"]), 7)
        self.assertIn("Inspired Ultimatum", active_pool())
        self.assertIn("Mnemonic Deluge", active_pool())
        self.assertTrue(all(r["difference_pp"] < -1 for r in q["temporarily_excluded"]))
