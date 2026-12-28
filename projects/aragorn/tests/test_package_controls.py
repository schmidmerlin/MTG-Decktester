import unittest
import run_package_controls as c

class PackageControls(unittest.TestCase):
    def test_reference_and_sizes(self):
        self.assertEqual(len(c.deck_for('R0')), 99)
        self.assertEqual(len(c.deck_for('A1')), 98)
        for key in c.CONFIGS:
            self.assertEqual(sum(map(c.sim.landopt,c.deck_for(key))),
                             sum(map(c.sim.landopt,c.ORIGINAL)))
        for n in c.GRANT:
            self.assertIn(n,c.deck_for('R1'))
        for n in c.CHEAP+c.SCALE:
            self.assertNotIn(n,c.deck_for('R1'))

    def test_vanilla_properties(self):
        for n in c.CHEAP+c.SCALE+c.GRANT:
            v='Vanilla control — '+n
            self.assertEqual(c.common.cost(v),c.common.cost(n))
            self.assertEqual(c.common.typ(v),c.common.typ(n))
            self.assertEqual(c.sim.spellcols(v),c.sim.spellcols(n))
            self.assertEqual(c.sim.power(v),c.common.mv(n))
            self.assertEqual(c.common.oracle(v),'')
            self.assertNotIn(v,c.sim.DORK)

    def test_granted_mana_survives(self):
        t=c.TaxTable(29100000,['board','board','board'],True,True)
        g=t.g
        g.board=[]
        g.turn=5
        p=g.addperm('Vanilla control — Bloom Tender')
        p['turn']=1
        self.assertFalse(any(q is p for q,_,_ in g.sources(c.AR if hasattr(c,'AR') else c.sim.cmd)))
        g.addperm('Enduring Vitality')
        self.assertTrue(any(q is p for q,_,_ in g.sources(c.sim.cmd)))

    def test_recon_and_alarm_are_distinct(self):
        self.assertIn('Intruder Alarm',c.deck_for('D1'))
        self.assertIn('Reconnaissance',c.deck_for('D1'))
        self.assertNotIn('Intruder Alarm',c.deck_for('A2'))
        self.assertIn('Reconnaissance',c.deck_for('A2'))

if __name__=='__main__': unittest.main()
