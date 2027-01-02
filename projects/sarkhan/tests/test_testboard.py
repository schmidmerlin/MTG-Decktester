import json
import unittest
from projects.sarkhan.testboard_pilot import TestboardPilot, EXTRA, FABLE, REFLECTION
from projects.sarkhan.remora_test import CommanderFirstRemora
from projects.sarkhan.battle import resolve_damage

class TestboardTest(unittest.TestCase):
    def setUp(self):
        self.t = TestboardPilot(seed=73)
        self.t.load_deck(["Island"] * 50 + ["Mountain"] * 49)
        self.t.hand = []
        self.t.players[0].turns = 4
        self.t.phase = "main"
        for n in ["Island", "Island", "Mountain", "Mountain", "Mountain"]:
            self.t.play_land(n)
        for _ in range(4):
            self.t.make_treasure()
        for player in self.t.players[1:]:
            player.mana = 0
            player.answers.clear()

    def test_all_cards_legal(self):
        self.assertEqual(len(EXTRA), 24)
        for n,d in EXTRA.items():
            with self.subTest(n=n):
                self.assertEqual(d["legalities"]["commander"], "legal")
                self.assertFalse(set(d["color_identity"]) - set("UR"))

    def test_every_card_cast_resolves(self):
        for n in EXTRA:
            with self.subTest(n=n):
                self.setUp()
                self.t.hand = [n]
                self.assertTrue(self.t.cast_card(n))
                self.assertTrue(any(e["event"] == "cast" and e.get("card") == n for e in self.t.log))

    def test_fable_chapters_and_transform(self):
        self.t.hand = [FABLE]
        self.t.cast_card(FABLE)
        self.assertIn("@GoblinShaman", self.t.names())
        self.t.hand = ["Mountain", "Island", "Mountain"]
        self.t.advance_sagas()
        self.assertEqual(len(self.t.hand), 3)
        self.t.advance_sagas()
        self.assertIn(REFLECTION, self.t.names())
        self.assertNotIn(FABLE, self.t.names())

    def test_remora_returns_on_dragon(self):
        self.t.put("Roiling Dragonstorm")
        p = self.t.put("Goldspan Dragon")
        self.t.permanent_effects(p, "Goldspan Dragon")
        self.assertIn("Roiling Dragonstorm", self.t.hand)

    def test_crucible_and_stormscale_static(self):
        d = self.t.put("Goldspan Dragon")
        power = d.power
        self.t.put("Crucible of Fire")
        self.assertEqual(d.power, power + 3)
        self.t.put("Stormscale Scion", token=True)
        self.assertEqual(d.power, power + 4)

    def test_storm_copies_previous_spells(self):
        self.t.spells_this_turn = 2
        self.t.hand = ["Stormscale Scion"]
        self.t.cast_card("Stormscale Scion")
        self.assertEqual(self.t.names().count("Stormscale Scion"), 3)

    def test_dragonologist_hexproof_only_untapped(self):
        self.t.put("Dragonologist")
        d = self.t.put("Goldspan Dragon")
        self.assertFalse(self.t.legal(d, "exile", 1))
        d.tapped = True
        self.assertTrue(self.t.legal(d, "exile", 1))

    def test_lathliss_excludes_tokens(self):
        self.t.put("Lathliss, Dragon Queen")
        p = self.t.put("Goldspan Dragon")
        self.t.permanent_effects(p, "Goldspan Dragon")
        tokens = sum(q.token for q in self.t.units(0))
        self.assertGreaterEqual(tokens, 1)
        q = self.t.put("Goldspan Dragon", token=True)
        before = len(self.t.units(0))
        self.t.permanent_effects(q, "Goldspan Dragon")
        self.assertEqual(len(self.t.units(0)), before)

    def test_chain_counts_all_creatures(self):
        self.t.put("Dragonologist")
        enemy = self.t.add(1, "unit", 2, 2)
        self.t.resolve_spell("Chain Reaction")
        self.assertIsNone(self.t.owner(enemy))

    def test_palisade_keeps_dragons(self):
        dragon = self.t.put("Goldspan Dragon")
        human = self.t.put("Dragonologist")
        self.t.resolve_spell("Raise the Palisade")
        self.assertEqual(self.t.owner(dragon), 0)
        self.assertIsNone(self.t.owner(human))
        self.assertIn("Dragonologist", self.t.hand)

    def test_bahamut_chapters(self):
        p = self.t.put("Summon: Bahamut")
        enemy = self.t.add(1, "unit", 2, 2)
        self.t.permanent_effects(p, "Summon: Bahamut")
        self.t.advance_sagas()
        self.assertIsNone(self.t.owner(enemy))
        before = len(self.t.hand)
        self.t.advance_sagas()
        self.assertEqual(len(self.t.hand), before + 2)
        self.t.advance_sagas()
        self.assertIsNone(self.t.owner(p))

    def test_lapis_and_offering(self):
        self.t.put("Lapis Orb of Dragonkind")
        self.assertTrue(any(self.t.labels.get(s.key) == "Lapis Orb of Dragonkind" for s in self.t.sources()))
        self.assertIsNotNone(self.t.offering_choice("Blast-Furnace Hellkite"))

    def test_remora_commander_priority(self):
        t = CommanderFirstRemora(seed=4)
        t.load_deck(["Island"] * 50 + ["Mountain"] * 49)
        for n in ("Island", "Mountain", "Mountain"):
            t.play_land(n)
        self.assertFalse(t.keep_remora(2))

    def test_sarkhan_copy_has_starting_loyalty(self):
        p = self.t.put("Sarkhan, Fireblood", token=True)
        self.assertEqual(p.loyalty, 3)
        self.t.utility_actions()

    def test_battle_lifelink(self):
        a = self.t.put("Goldspan Dragon")
        a.traits = tuple(set(a.traits) | {"lifelink"})
        battle = self.t.put("Invasion of Tarkir")
        battle.kind, battle.defense = "battle", 5
        life = self.t.players[0].life
        resolve_damage(self.t, [(a,battle,1)], 1)
        self.assertEqual(self.t.players[0].life, life + a.power)

if __name__ == "__main__":
    unittest.main()
