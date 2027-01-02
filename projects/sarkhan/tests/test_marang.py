import unittest
from projects.sarkhan.testboard_pilot import TestboardPilot

class MarangTest(unittest.TestCase):
    def setUp(self):
        self.t=TestboardPilot(seed=61)
        self.t.load_deck(["Island"]*50+["Mountain"]*49)
        self.t.hand=[]
        self.t.players[0].turns=4
        self.t.phase="main"
        for n in ["Island","Island","Mountain","Mountain","Mountain","Mountain"]:
            self.t.play_land(n)
        for p in self.t.players[1:]:
            p.mana=0
            p.answers.clear()

    def test_entry_bounces_two_other_nonlands(self):
        a=self.t.add(1,"unit",5,5)
        b=self.t.add(2,"engine",0,0)
        land=self.t.add(3,"land")
        self.t.hand=["Marang River Regent"]
        self.assertTrue(self.t.cast_card("Marang River Regent"))
        self.assertIsNone(self.t.owner(a))
        self.assertIsNone(self.t.owner(b))
        self.assertEqual(self.t.owner(land),3)
        self.assertIn("Marang River Regent",self.t.names())
        self.assertTrue(any(e["event"]=="marang_bounce" and len(e["targets"])==2 for e in self.t.log))

    def test_entry_does_not_target_hexproof_or_itself(self):
        q=self.t.add(1,"unit",4,4,("hexproof",))
        p=self.t.put("Marang River Regent")
        self.t.marang_bounce(p)
        self.assertEqual(self.t.owner(q),1)
        self.assertEqual(self.t.owner(p),0)

    def test_body_preferred_when_affordable(self):
        self.t.hand=["Marang River Regent"]
        self.assertFalse(self.t.marang_omen_wanted("main"))

    def test_omen_defers_for_commander(self):
        for p in self.t.pieces(0):
            if p.kind=="land" and self.t.labels[p.uid]=="Mountain" and p.uid in [q.uid for q in self.t.pieces(0) if self.t.labels.get(q.uid)=="Mountain"][:2]:
                p.tapped=True
        self.t.hand=["Marang River Regent"]
        self.assertFalse(self.t.marang_omen_wanted("main"))
        self.assertTrue(self.t.marang_omen_wanted("end_step"))

    def test_omen_resolves_and_shuffles(self):
        self.t.hand=["Marang River Regent"]
        before=len(self.t.library)
        self.assertTrue(self.t.cast_marang_omen("end_step"))
        self.assertEqual(len(self.t.hand),2)
        self.assertEqual(len(self.t.library),before-2)
        self.assertIn("Marang River Regent",self.t.library)
        self.assertNotIn("Marang River Regent",self.t.graveyard)

    def test_countered_omen_goes_to_graveyard(self):
        self.t.hand=["Marang River Regent"]
        self.t.counter_development=lambda *args: True
        before=len(self.t.library)
        self.assertTrue(self.t.cast_marang_omen("end_step"))
        self.assertEqual(len(self.t.library),before)
        self.assertIn("Marang River Regent",self.t.graveyard)

    def test_main_waits_for_other_play(self):
        for p in self.t.pieces(0):
            if p.kind=="land" and self.t.labels[p.uid]=="Mountain" and p.uid in [q.uid for q in self.t.pieces(0) if self.t.labels.get(q.uid)=="Mountain"][:2]:
                p.tapped=True
        self.t.hand=["Marang River Regent","Sol Ring"]
        self.assertFalse(self.t.marang_omen_wanted("main"))

if __name__=="__main__":
    unittest.main()
