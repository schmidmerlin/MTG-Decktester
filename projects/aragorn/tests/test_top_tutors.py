import unittest
import sim
import run_accepted_exploratory as r
import combined_card_rules as rules


class TopTutorTests(unittest.TestCase):
    def exercise(self, name, predicate):
        four=r.base.engine.common.Four
        original=four.__init__
        seen={}
        def setup(table,*args,**kwargs):
            original(table,*args,**kwargs)
            g=table.g
            if name in g.lib:g.lib.remove(name);g.hand.append(name)
            for n in [n for n in g.lib if sim.land(n) and n not in sim.FETCH][:9]:
                g.lib.remove(n);g.playland(n)
            plan=g.payment(name)
            self.assertIsNotNone(plan)
            g.cast(name,plan)
            seen['top']=g.lib[-1]
            seen['matches']=predicate(g.lib[-1])
            seen['in_hand']=name in g.hand
        four.__init__=setup
        try:
            old=next(n for n in r.base.engine.original_main if not sim.landopt(n))
            result=r.base.engine.task(('B4',dict(id=0,removed=[old],added=[name]),12001))
            self.assertNotEqual(result['outcome'],'error',result.get('error'))
            self.assertTrue(seen)
            self.assertTrue(seen['matches'],seen)
            self.assertFalse(seen['in_hand'])
        finally:four.__init__=original

    def test_enlightened(self):
        self.exercise('Enlightened Tutor',lambda n:bool({'Artifact','Enchantment'} & set(sim.typ(n).split(' — ')[0].split())))

    def test_mystical(self):
        self.exercise('Mystical Tutor',lambda n:bool({'Instant','Sorcery'} & set(sim.typ(n).split(' — ')[0].split())))

    def test_worldly(self):
        self.exercise('Worldly Tutor',sim.iscre)
