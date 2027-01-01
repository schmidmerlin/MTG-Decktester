import unittest
from projects.sarkhan.pilot import SarkhanPilot
from projects.sarkhan.rules import COMMANDER


class PilotPathTest(unittest.TestCase):
    def setUp(self):
        self.t = SarkhanPilot(seed=7)
        self.t.load_deck(["Island"] * 50 + ["Mountain"] * 49)

    def test_cast_commander_and_dragon(self):
        t = self.t
        t.hand = [COMMANDER, "Ganax, Astral Hunter"]
        for n in ("Island", "Mountain", "Mountain", "Mountain", "Mountain", "Mountain", "Mountain"):
            t.play_land(n)
        t.command = True
        self.assertTrue(t.cast_card(COMMANDER, command=True))
        self.assertTrue(t.cast_card("Ganax, Astral Hunter"))
        commander = next(p for p in t.pieces(0) if p.commander)
        self.assertEqual(getattr(commander, "copied_from", None), "Ganax, Astral Hunter")
        self.assertIn("@Treasure", t.names())
        t.cleanup_sarkhan()
        self.assertFalse(hasattr(commander, "copied_from"))

    def test_signet_payment_on_table(self):
        t = self.t
        t.play_land("Mountain")
        t.put("Izzet Signet")
        t.hand = ["Arcane Denial"]
        self.assertIsNotNone(t.payment("Arcane Denial"))
        self.assertTrue(t.pay_card("Arcane Denial"))
        self.assertTrue(all(p.tapped for p in t.pieces(0)))

    def test_draconic_visitor_replaces_treasure(self):
        t = self.t
        t.put("Draconic Visitor")
        t.make_treasure()
        self.assertNotIn("@Treasure", t.names())
        self.assertTrue(any(t.is_dragon(p) and p.power == 5 for p in t.pieces(0)))
