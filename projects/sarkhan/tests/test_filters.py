import unittest
from projects.gandalf.mana import Source
from projects.sarkhan.mana import filtered_payment


class FiltersTest(unittest.TestCase):
    def test_signet_needs_input(self):
        filters = [(1, ("1",), ("UR",))]
        self.assertIsNone(filtered_payment(("U", "R"), [], (), filters))
        result = filtered_payment(("U", "R"), [Source(2, ("C",))], (), filters)
        self.assertIsNotNone(result)
        self.assertEqual({s.key for s, _ in result[0]}, {1, 2})

    def test_filter_cannot_pay_itself(self):
        sources = [Source(1, ("C",))]
        self.assertIsNone(filtered_payment(("U", "R"), sources, (), [(1, ("1",), ("UR",))]))
