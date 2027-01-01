import unittest
from projects.sarkhan.pilot import SarkhanPilot
from projects.sarkhan.battle import select_attacks, divert_before_blocks, resolve_damage


class BattleTest(unittest.TestCase):
    def setUp(self):
        self.t = SarkhanPilot(seed=40)
        self.t.load_deck(["Island"] * 50 + ["Mountain"] * 49)
        self.battle = self.t.put("Invasion of Tarkir")
        self.t.permanent_effects(self.battle, "Invasion of Tarkir")
        self.battle.protector = 1
        self.a = self.t.put("Ancient Copper Dragon")

    def test_player_lethal_preferred(self):
        self.t.players[1].life = 6
        self.assertEqual(select_attacks(self.t, [(self.a, 1)]), [])

    def test_other_player_not_redirected(self):
        self.assertEqual(select_attacks(self.t, [(self.a, 2)]), [])

    def test_legal_blocker_keeps_player_target(self):
        self.t.add(1, "unit", 2, 2, traits=("reach",))
        self.assertEqual(select_attacks(self.t, [(self.a, 1)]), [])

    def test_new_blocker_after_declaration_keeps_attack(self):
        attacks = [(self.a, 1)]
        selected = select_attacks(self.t, attacks)
        self.t.add(1, "unit", 2, 2, traits=("flying",))
        self.assertEqual(divert_before_blocks(self.t, attacks, selected), [])
        self.assertEqual(attacks, [(self.a, 1)])

    def test_first_strike_and_double_strike_steps(self):
        self.a.traits = ("flying", "double")
        self.a.power = 3
        attacks = [(self.a, 1)]
        selected = divert_before_blocks(self.t, attacks, select_attacks(self.t, attacks))
        self.assertEqual(attacks, [])
        resolve_damage(self.t, selected, 0)
        self.assertEqual(self.battle.defense, 2)
        resolve_damage(self.t, selected, 1)
        self.assertIsNone(self.t.owner(self.battle))
        self.assertIn("Defiant Thundermaw", self.t.names())

    def test_removed_attacker_does_not_damage(self):
        attacks = [(self.a, 1)]
        selected = divert_before_blocks(self.t, attacks, select_attacks(self.t, attacks))
        self.t.remove(self.a, "destroy", "test", 1)
        resolve_damage(self.t, selected, 1)
        self.assertEqual(self.battle.defense, 5)

    def test_minimum_force_preserves_other_player_damage(self):
        small = self.t.put("Goldspan Dragon")
        small.power = 5
        selected = select_attacks(self.t, [(self.a, 1), (small, 1)])
        self.assertEqual([a.uid for a, _, _ in selected], [small.uid])
