import unittest
import run_accepted_exploratory as r
import sim


class MulticolorTests(unittest.TestCase):
    def test_spell_triggers(self):
        four=r.base.engine.common.Four
        original=four.__init__
        observed={}
        def setup(table,*args,**kwargs):
            original(table,*args,**kwargs)
            g=table.g
            for n in ('Hero of Precinct One','General Ferrous Rokiric'):
                if n in g.lib:g.lib.remove(n)
                if n in g.hand:g.hand.remove(n)
                g.enter_cre(g.addperm(n))
            before=len(g.board)
            g.cast_triggers('Arcane Denial')
            observed['mono']=len(g.board)-before
            before=len(g.board)
            g.cast_triggers("Eladamri's Call")
            observed['tokens']=[p for p in g.board[before:] if p['token']]
            table.mirror()
            observed['types']=[x.card_types for x in table.pieces(0) if x.ref.get('token')=='golem']
        four.__init__=setup
        try:
            result=r.base.engine.task(('B4',dict(id=0,removed=[],added=[]),12009))
            self.assertNotEqual(result['outcome'],'error',result.get('error'))
            self.assertEqual(observed['mono'],0)
            self.assertEqual({p['token'] for p in observed['tokens']},{'human','golem'})
            self.assertTrue(all(p['p']==p['t']==4 for p in observed['tokens'] if p['token']=='golem'))
            self.assertIn({'artifact','creature'},observed['types'])
        finally:four.__init__=original
