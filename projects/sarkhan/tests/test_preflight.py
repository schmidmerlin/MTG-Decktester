import unittest
from projects.sarkhan.preflight import check


class PreflightTest(unittest.TestCase):
    def test_incomplete_pilot_cannot_be_approved(self):
        result = check()
        self.assertFalse(result["ready"])
        self.assertTrue(result["unvalidated_cards"])
