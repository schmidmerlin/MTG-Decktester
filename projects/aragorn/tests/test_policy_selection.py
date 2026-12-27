import unittest
import run_current  # initializes the legacy import path
import bridge
from aragorn_policy import AragornPolicy06


class PolicySelectionTests(unittest.TestCase):
    def test_policy_is_injected_without_aragorn_inheritance(self):
        class ExamplePolicy:
            def priority(self, card):
                return 42
        hero = bridge.hero_with_policy(ExamplePolicy)
        self.assertTrue(issubclass(hero, ExamplePolicy))
        self.assertFalse(issubclass(hero, AragornPolicy06))
        self.assertTrue(issubclass(bridge.Hero, AragornPolicy06))
