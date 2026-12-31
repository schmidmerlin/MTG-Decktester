import json
import unittest
from projects.gandalf.audit import HERE
from projects.gandalf.pool_review import data


class AdvancedPoolTests(unittest.TestCase):
    def test_deferred_pool_card_identities(self):
        pool = json.loads((HERE/"advanced_testpool.json").read_text())
        names = [r["card"] for r in pool["cards"]]
        self.assertEqual(len(names), len(set(names)))
        self.assertEqual(pool["status"], "deferred")
        for n in names:
            self.assertEqual(data()[n]["legalities"]["commander"], "legal")
            self.assertLessEqual(set(data()[n]["color_identity"]), set("WUR"))
