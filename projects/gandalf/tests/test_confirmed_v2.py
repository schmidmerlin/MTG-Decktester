import unittest
from projects.gandalf.run_confirmed_v2 import base, IN, OUT, SWAPS
from projects.gandalf.run_fixed_baseline import reference
from projects.gandalf.pool_review import legal_deck

class ConfirmedV2Tests(unittest.TestCase):
    def test_only_confirmed_changes(self):
        old=set(reference()); new=set(base())
        self.assertEqual(old-new,set(SWAPS))
        self.assertEqual(new-old,set(SWAPS.values()))
        self.assertIn("Arcane Signet",new)
        self.assertNotIn("Mnemonic Deluge",new)

    def test_all_45_swaps_legal_and_single(self):
        main=base()
        for incoming in IN:
            for outgoing in OUT:
                trial=[incoming if n==outgoing else n for n in main]
                self.assertTrue(legal_deck(trial))
                self.assertEqual(set(main)-set(trial),{outgoing})
                self.assertEqual(set(trial)-set(main),{incoming})
