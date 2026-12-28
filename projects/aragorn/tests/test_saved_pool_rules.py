import unittest
import run_accepted_exploratory
import saved_pool_rules as rules
rules.install()

class SavedPoolRulesTests(unittest.TestCase):
    def setUp(self):
        from dual import Four
        self.t=Four(12041,("board","ramp","artifacts"))
        self.g=self.t.g
        self.g.turn=4
        self.g.hand=[]
        self.g.pool=[]
        self.g.floats=[]

    def test_simian_exile_for_red(self):
        g=self.g;g.hand=[rules.SIMIAN]
        plan=g.paycost((0,["R"],[]))
        self.assertIsNotNone(plan)
        g.pay(plan)
        self.assertNotIn(rules.SIMIAN,g.hand)
        self.assertNotIn(rules.SIMIAN,g.grave)

    def test_starting_town_entry(self):
        g=self.g
        for turn,tapped in [(1,False),(3,False),(4,True)]:
            g.turn=turn;g.playland(rules.TOWN)
            self.assertEqual(g.board[-1]["tap"],tapped)

    def test_starting_town_payment(self):
        g=self.g;g.turn=2;g.playland(rules.TOWN)
        life=g.life
        plan=g.paycost((0,["R"],[]));self.assertIsNotNone(plan);g.pay(plan)
        self.assertEqual(g.life,life-1)
        g.board[-1]["tap"]=False
        plan=g.paycost((1,[],[]));self.assertIsNotNone(plan);g.pay(plan)
        self.assertEqual(g.life,life-1)

    def test_reflecting_pool(self):
        g=self.g;g.playland(rules.POOL)
        p=g.board[-1]
        self.assertEqual(g.land_options(p)[0],[])
        g.playland("Forest")
        self.assertIn("G",g.land_options(p)[0])
        g.playland("Starting Town")
        self.assertTrue(set("CWUBRG")<=set(g.land_options(p)[0]))

    def test_shards_creature_entry(self):
        g=self.g;t=self.t
        g.addperm(rules.SHARDS)
        enemy=t.add(1,"gear")
        t.mirror()
        p=g.addperm("Birds of Paradise")
        g.enter_cre(p)
        self.assertNotIn(enemy,t.players[1].board)

    def test_shards_noncreature_artifact_entry(self):
        g=self.g;t=self.t
        g.addperm(rules.SHARDS)
        enemy=t.add(1,"gear")
        t.mirror()
        g.addperm("Arcane Signet")
        self.assertNotIn(enemy,t.players[1].board)

    def test_heronblade_mana(self):
        g=self.g;p=g.addperm("Heronblade Elite");p["turn"]=1
        p["counters"]=2
        opts=[o for q,o,_ in g.sources("Aragorn, the Uniter") if q["id"]==p["id"]]
        self.assertTrue(opts)
        self.assertIn("RRR",opts[0])
