import unittest
from projects.gandalf.future_pool import rows


class FuturePoolTests(unittest.TestCase):
    def test_names_and_duplicates(self):
        r = rows()
        self.assertEqual(len(r), 18)
        self.assertEqual(len({x["card"] for x in r}), 18)
        self.assertTrue(all(x["commander_legal"] == "legal" and x["in_jeskai"] for x in r))
        self.assertEqual(sum(x["origin"] == "new" for x in r), 11)
        self.assertTrue(all(x["status"] == "future_unverified" for x in r))
