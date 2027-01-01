import unittest
from projects.sarkhan.audit import audit


class AuditTest(unittest.TestCase):
    def test_submitted_list(self):
        self.assertEqual(audit(), {"cards": 100, "unique": 91, "errors": []})
