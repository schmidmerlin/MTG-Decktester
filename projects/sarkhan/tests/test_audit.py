import unittest
from projects.sarkhan.audit import audit


class AuditTest(unittest.TestCase):
    def test_submitted_list(self):
        result = audit()
        self.assertEqual("Expected 100 cards" in result["errors"], result["cards"] != 100)

    def test_commander_is_not_counted_twice(self):
        from projects.sarkhan.audit import HERE
        lines = (HERE / "baseline.txt").read_text().splitlines()
        self.assertEqual(sum(int(l.split(" ", 1)[0]) for l in lines
                             if l.endswith(" Sarkhan, Soul Aflame")), 1)
