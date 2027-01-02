import unittest
from projects.sarkhan.testboard_pilot import TestboardPilot

class CurrentCardsTest(unittest.TestCase):
    def setUp(self):
        self.t=TestboardPilot(seed=33)
        self.t.load_deck(["Island"]*50+["Mountain"]*49)
        self.t.hand=[]
        self.t.phase="main"
        self.t.players[0].turns=4
        for n in ["Island","Island","Island","Mountain","Mountain","Mountain"]:
            self.t.play_land(n)
        for p in self.t.players[1:]:
            p.mana=0
            p.answers.clear()

    def test_drain_delays_colorless_until_next_main(self):
        t=self.t
        t.active=1
        t.stack_spell=("creature",5)
        t.hand=["Mana Drain"]
        self.assertTrue(t.answer(0,"counter","unit"))
        self.assertEqual(t.mana_pool,[])
        self.assertEqual(len(t.drain_mana_pending),5)
        t.release_drain_mana()
        self.assertEqual(t.mana_pool,[])
        t.players[0].turns+=1
        t.draw("turn")
        self.assertEqual(t.mana_pool,["C"]*5)
        self.assertIn("Mana Drain",t.graveyard)

    def test_drain_own_turn_postcombat(self):
        t=self.t
        t.active=0
        t.stack_controller=1
        t.stack_spell=("instant",3)
        t.hand=["Mana Drain"]
        self.assertTrue(t.answer(0,"counter","spell"))
        t.release_drain_mana()
        self.assertEqual(t.mana_pool,[])
        t.release_drain_mana(postcombat=True)
        self.assertEqual(t.mana_pool,["C"]*3)

    def test_swan_song_rejects_creature_and_artifact(self):
        t=self.t
        t.active=1
        t.hand=["Swan Song"]
        for typ in ("creature","artifact","unknown"):
            t.stack_spell=(typ,3)
            self.assertFalse(t.answer(0,"counter","spell"))
        self.assertIn("Swan Song",t.hand)

    def test_swan_song_creates_bird_for_controller(self):
        t=self.t
        t.active=1
        t.stack_spell=("enchantment",4)
        t.hand=["Swan Song"]
        self.assertTrue(t.answer(0,"counter","engine"))
        bird=t.units(1)[-1]
        self.assertEqual((bird.power,bird.tough),(2,2))
        self.assertIn("flying",bird.traits)
        self.assertIn("Swan Song",t.graveyard)

    def test_seize_discards_as_cost_and_resolves(self):
        t=self.t
        t.hand=["Seize the Spoils","Ancient Copper Dragon"]
        before=len(t.library)
        self.assertTrue(t.cast_card("Seize the Spoils"))
        self.assertIn("Ancient Copper Dragon",t.graveyard)
        self.assertEqual(len(t.library),before-2)
        self.assertIn("@Treasure",t.names())

    def test_seize_countered_still_discards_without_reward(self):
        t=self.t
        t.hand=["Seize the Spoils","Ancient Copper Dragon"]
        t.counter_development=lambda *a: True
        before=len(t.library)
        self.assertTrue(t.cast_card("Seize the Spoils"))
        self.assertIn("Ancient Copper Dragon",t.graveyard)
        self.assertIn("Seize the Spoils",t.graveyard)
        self.assertEqual(len(t.library),before)
        self.assertNotIn("@Treasure",t.names())

    def test_seize_requires_discard(self):
        self.t.hand=["Seize the Spoils"]
        self.assertFalse(self.t.cast_card("Seize the Spoils"))

    def test_shimmer_hexproof_and_artifact_activation(self):
        t=self.t
        d=t.put("Shimmer Dragon")
        for _ in range(4):
            t.make_treasure()
        self.assertFalse(t.legal(d,"exile",1))
        before=len(t.hand)
        t.phase="end"
        t.use_shimmer()
        self.assertEqual(len(t.hand),before+2)
        self.assertEqual(sum(p.tapped for p in t.shimmer_artifacts()),4)
        t.remove(t.shimmer_artifacts()[0],"sacrifice","test",0)
        self.assertTrue(t.legal(d,"exile",1))

    def test_firkraag_goads_when_dragon_attacks(self):
        t=self.t
        t.put("Firkraag, Cunning Instigator")
        d=t.put("Goldspan Dragon")
        enemy=t.add(1,"unit",3,3)
        t.after_attackers(0,[(d,1)])
        self.assertEqual(getattr(enemy,"goad_until",-1),t.players[0].turns)

    def test_firkraag_does_not_target_hexproof(self):
        t=self.t
        t.put("Firkraag, Cunning Instigator")
        d=t.put("Goldspan Dragon")
        enemy=t.add(1,"unit",3,3,("hexproof",))
        t.after_attackers(0,[(d,1)])
        self.assertFalse(hasattr(enemy,"goad_until"))

    def test_terror_triggers_for_non_dragon_creature(self):
        t=self.t
        t.put("Terror of the Peaks")
        t.hand=["Magda, Brazen Outlaw"]
        before=sum(p.life for p in t.players[1:])
        self.assertTrue(t.cast_card("Magda, Brazen Outlaw"))
        self.assertEqual(before-sum(p.life for p in t.players[1:]),2)

    def test_roiling_draws_discards_and_returns_on_dragon(self):
        t=self.t
        t.hand=["Roiling Dragonstorm","Ancient Copper Dragon"]
        before=len(t.library)
        self.assertTrue(t.cast_card("Roiling Dragonstorm"))
        self.assertEqual(len(t.library),before-2)
        p=t.put("Goldspan Dragon")
        t.permanent_effects(p,"Goldspan Dragon")
        self.assertIn("Roiling Dragonstorm",t.hand)

if __name__=="__main__":
    unittest.main()
