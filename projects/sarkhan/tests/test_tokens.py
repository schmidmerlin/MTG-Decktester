import unittest
from projects.sarkhan.token_rules import token_plan


class TokenRulesTest(unittest.TestCase):
    def test_treasure_replaced_once(self):
        self.assertEqual(token_plan("Treasure", 3, visitor_count=2),
                         ("Dragon 5/5 flying", 3))

    def test_creature_token_unchanged(self):
        self.assertEqual(token_plan("Dragon 6/6 flying", 2, visitor_count=1),
                         ("Dragon 6/6 flying", 2))

    def test_no_visitor(self):
        self.assertEqual(token_plan("Treasure", 1, visitor_count=0), ("Treasure", 1))
