"""Exercise the shared multiplayer land rule in the active Aragorn pilot."""
import unittest
import run_accepted_exploratory as adapter


class MultiplayerLandTests(unittest.TestCase):
    def land(self, name, opponents):
        hero = adapter.base.engine.bridge.Hero
        game = hero.__new__(hero)
        game.nonce = 0
        game.turn = 1
        game.board = []
        game.hp = [40] * opponents + [0] * (3-opponents)
        game.life = 40
        game.md = 0
        game.fetching = True
        game.landed = set()
        game.slot = None
        game.playland(name)
        return game.board[-1]

    def test_spire_garden_two_opponents(self):
        for opponents in (2, 3):
            p = self.land("Spire Garden", opponents)
            self.assertTrue(p["land"])
            self.assertFalse(p["tap"])

    def test_spire_garden_one_or_zero_opponents(self):
        for opponents in (0, 1):
            self.assertTrue(self.land("Spire Garden", opponents)["tap"])

    def test_existing_dual_condition(self):
        for n in ("Bountiful Promenade", "Rejuvenating Springs", "Sea of Clouds",
                  "Spectator Seating"):
            self.assertFalse(self.land(n, 3)["tap"])
            self.assertTrue(self.land(n, 1)["tap"])
