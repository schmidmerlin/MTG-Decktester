import unittest
import run_accepted_exploratory
import saved_pool_rules
import branch_card_rules
saved_pool_rules.install()
branch_card_rules.install()

class BranchCardRulesTests(unittest.TestCase):
    def setUp(self):
        from dual import Four
        self.t=Four(12041,("board","ramp","artifacts"))
        self.g=self.t.g
        self.g.turn=4
        self.g.safe=False;self.g.muted=False;self.g.realhp=[40,40,40]

    def test_vampire_other_small_once_each_turn(self):
        g=self.g;g.board=[]
        v=g.addperm("Welcoming Vampire");draws=[]
        g.draw=lambda k=1,source=None:draws.append((k,source))
        g.enter_cre(v)
        g.enter_cre(g.addperm("Birds of Paradise"))
        g.token()
        self.assertEqual(draws,[(1,"Welcoming Vampire")])
        g.turn+=1;g.token()
        self.assertEqual(len(draws),2)
        g.turn+=1;p=g.addperm("Adeline, Resplendent Cathar");p["counters"]=5
        g.enter_cre(p)
        self.assertEqual(len(draws),2)

    def test_torens_training_needs_larger_attacker(self):
        g=self.g;g.board=[]
        tor=g.addperm("Torens, Fist of the Angels")
        small=g.addperm("Birds of Paradise")
        g.attacking([tor,small]);self.assertEqual(tor["counters"],0)
        small["counters"]=4
        g.attacking([tor,small]);self.assertEqual(tor["counters"],1)

    def test_torens_creature_cast_creates_token(self):
        g=self.g;g.board=[];g.addperm("Torens, Fist of the Angels")
        before=len(g.creatures())
        g.cast_triggers("Birds of Paradise")
        self.assertEqual(len(g.creatures()),before+1)
        self.assertEqual(g.creatures()[-1]["token"],"twotone")

    def test_signet_mana(self):
        g=self.g;g.board=[];g.addperm("Arcane Signet")
        opts=[o for p,o,r in g.sources("Aragorn, the Uniter") if p["n"]=="Arcane Signet"]
        self.assertTrue(opts)
        self.assertTrue(set("WURG")<=set(opts[0]))

    def test_forth_creates_hasty_knights(self):
        g=self.g;g.board=[];g.current_x=2;g.monarch=False
        g.resolve("Forth Eorlingas!")
        knights=[p for p in g.creatures() if p["token"]=="knight"]
        self.assertEqual(len(knights),2)
        self.assertTrue(all(g.ready(p) for p in knights))
        self.assertFalse(g.monarch)

    def test_forth_monarch_only_on_damage(self):
        g=self.g;g.forth_cast=True;g.monarch=False
        p=g.addperm("Birds of Paradise")
        g.recordhit(0,p,0);self.assertFalse(g.monarch)
        g.recordhit(0,p,1);self.assertTrue(g.monarch)

if __name__=="__main__":unittest.main()
