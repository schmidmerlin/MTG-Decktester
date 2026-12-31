import unittest
from projects.gandalf.run_confirmed_v3 import main_deck, SWAPS
from projects.gandalf.run_confirmed_v2 import base
from projects.gandalf.pool_review import legal_deck

class ConfirmedV3Tests(unittest.TestCase):
    def test_accepted_changes_only(self):
        old=set(base()); new=set(main_deck())
        self.assertEqual(old-new,set(SWAPS))
        self.assertEqual(new-old,set(SWAPS.values()))
        self.assertIn("Arcane Signet",new)
        self.assertTrue(legal_deck(main_deck()))
