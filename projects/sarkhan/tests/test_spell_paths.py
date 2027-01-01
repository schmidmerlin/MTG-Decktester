import unittest
from projects.sarkhan.pilot import SarkhanPilot
from projects.sarkhan.mana import BASICS, DUALS, MODAL, FETCH


class SpellPaths(unittest.TestCase):
    def table(self):
        t = SarkhanPilot(seed=23)
        t.load_deck(["Island"] * 50 + ["Mountain"] * 49)
        t.hand = []
        return t

    def test_all_land_faces_can_enter(self):
        for name in set(BASICS) | set(DUALS) | set(MODAL):
            with self.subTest(card=name):
                t = self.table()
                t.library = ["Island", "Mountain", "Steam Vents"]
                self.assertTrue(t.play_land(name))
                self.assertTrue(any(p.kind == "land" for p in t.pieces(0)))

    def test_main_spells_resolve(self):
        names = ["Blasphemous Act", "Desolation of Smaug", "Valakut Awakening",
                 "Sea Gate Restoration", "Jeska's Will", "Vandalblast", "Cyclonic Rift",
                 "Shatterskull Smashing", "Rapid Hybridization", "Reality Shift", "Resculpt",
                 "Sink into Stupor"]
        for name in names:
            with self.subTest(card=name):
                t = self.table()
                t.library = ["Mountain"] * 30
                t.add(1, "unit", 3, 3)
                t.add(1, "mana_rock")
                t.resolve_spell(name, 4)

    def test_counter_cards_pay_and_leave_hand(self):
        for name in ["Counterspell", "Arcane Denial", "An Offer You Can't Refuse",
                     "Stubborn Denial", "Strix Serenade", "Wash Away"]:
            with self.subTest(card=name):
                t = self.table()
                for _ in range(4):
                    t.play_land("Island")
                t.put("Goldspan Dragon")
                t.hand = [name]
                t.active = 1
                why = "unit" if name == "Strix Serenade" else "spell"
                self.assertTrue(t.answer(0, "counter", why))
                self.assertNotIn(name, t.hand)
                self.assertIn(name, t.graveyard)

    def test_wash_away_cleave_requires_three_mana(self):
        t = self.table()
        t.play_land("Island")
        t.hand = ["Wash Away"]
        self.assertFalse(t.answer(0, "counter", "spell"))
        self.assertIn("Wash Away", t.hand)

    def test_swat_requires_alternative_target(self):
        t = self.table()
        p = t.put("Goldspan Dragon")
        for _ in range(3):
            t.play_land("Mountain")
        t.hand = ["Deflecting Swat"]
        t.sync_responses()
        t.targeted(1, p, "exile")
        self.assertIn("Deflecting Swat", t.hand)

    def test_otawara_channel_is_not_played_or_cast(self):
        t = self.table()
        t.hand = ["Otawara, Soaring City"]
        for _ in range(3):
            t.play_land("Island")
        t.put("Sarkhan, Soul Aflame", commander=True)
        target = t.add(1, "unit", 5, 5)
        self.assertTrue(t.respond_remove(0, target, "test"))
        self.assertIsNone(t.owner(target))
        self.assertIn("Otawara, Soaring City", t.graveyard)
        self.assertFalse(any(e["event"] in ("cast", "land") and e.get("card") == "Otawara, Soaring City"
                             for e in t.log))
