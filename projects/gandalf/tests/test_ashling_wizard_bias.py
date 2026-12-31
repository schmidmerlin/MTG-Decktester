import unittest

from projects.gandalf.rules import GANDALF
from projects.gandalf.tests.test_card_paths import fixture


class AshlingWizardBiasTests(unittest.TestCase):
    def setup_back(self):
        t = fixture()
        p = t.put("Ashling, Rekindled")
        t.transform(p)
        return t, p

    def test_preserves_free_spell_window_with_gandalf_in_command(self):
        t, p = self.setup_back()
        t.hand = ["Frantic Search"]  # MV 3: available at 2 legendary Wizards
        t.put(GANDALF, commander=True)
        t.command = False
        t.ashling_start()
        self.assertEqual(p.face, 1)
        self.assertEqual(t.wizard_count(legendary=True), 2)
        self.assertEqual(len(t.restricted_mana), 2)

    def test_preserves_window_before_gandalf_arrives(self):
        t, p = self.setup_back()
        # Ashling alone permits MV 2 when Gandalf arrives.
        t.hand = ["Arcane Signet", "Swords to Plowshares"]
        t.ashling_start()
        self.assertEqual(p.face, 1)

    def test_can_loot_without_gandalf_or_window(self):
        t, p = self.setup_back()
        t.command = False
        t.hand = ["Island"]
        t.ashling_start()
        self.assertEqual(p.face, 0)
        t.resolve_gandalf_triggers()
        self.assertIn("Island", t.graveyard)

    def test_front_still_transforms_when_blue_available(self):
        t = fixture()
        p = t.put("Ashling, Rekindled")
        t.ashling_start()
        self.assertEqual(p.face, 1)
        self.assertEqual(t.wizard_count(legendary=True), 1)
