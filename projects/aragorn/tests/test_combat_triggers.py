import unittest
import run_accepted_exploratory as r


class CombatTriggerTests(unittest.TestCase):
    def exercise(self,name,check):
        four=r.base.engine.common.Four;original=four.__init__;seen=[]
        def setup(t,*args,**kwargs):
            original(t,*args,**kwargs);g=t.g
            p=g.addperm(name)
            g.realhp=[40]*3;g.hits=[]
            check(t,g,p);seen.append(True)
        four.__init__=setup
        try:
            result=r.base.engine.task(('B4',dict(id=0,removed=[],added=[]),12025))
            self.assertNotEqual(result['outcome'],'error',result.get('error'))
            self.assertTrue(seen)
        finally:four.__init__=original

    def test_toski(self):
        def check(t,g,p):
            calls=[];g.draw=lambda k=1,source=None:calls.append(source)
            g.recordhit(0,p,1)
            self.assertEqual(calls,['Toski, Bearer of Secrets'])
            t.mirror()
            x=next(x for x in t.pieces(0) if x.ref is p)
            self.assertFalse(t.remove(x,'destroy','test',1))
        self.exercise('Toski, Bearer of Secrets',check)

    def test_ohran(self):
        def check(t,g,p):
            calls=[];g.draw=lambda k=1,source=None:calls.append(source)
            g.recordhit(0,p,1)
            self.assertEqual(calls,['Ohran Frostfang'])
        self.exercise('Ohran Frostfang',check)

    def test_natures_will(self):
        def check(t,g,p):
            g.playland('Forest');land=g.permanents('Forest')[0];land['tap']=True
            t.players[1].mana=5;t.players[1].rocks=1
            g.recordhit(0,g.token(),1)
            self.assertFalse(land['tap'])
            self.assertEqual(t.players[1].mana,1)
        self.exercise("Nature's Will",check)
