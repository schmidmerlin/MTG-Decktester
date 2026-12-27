import unittest
from types import SimpleNamespace
import run_accepted_exploratory
import testboard_pilot as rules
import bridge


class RemovalTests(unittest.TestCase):
    def exercise(self, name, types, expected_mode, tokens=0):
        events=[]
        x=SimpleNamespace(card_types=set(types),token=False,kind='unit')
        g=SimpleNamespace(hand=[name],payment=lambda n:([],{},[],[]),
                          pay=lambda plan:events.append('paid'),cast_log=[],
                          turn=3,cast_triggers=lambda n:events.append(('cast',n)))
        def add(owner,kind,*args,**kwargs):
            events.append(('token',kind))
            return SimpleNamespace(name='')
        def targeted(actor,target,mode):
            events.append(('target',mode))
            return True
        t=SimpleNamespace(g=g,players=[SimpleNamespace(alive=True)],
            legal=lambda target,mode,actor:True,owner=lambda target:1,
            targeted=targeted,add=add,note=lambda *a,**k:None)
        bridge.Adapter.spot(t,x)
        self.assertIn(('target',expected_mode),events)
        self.assertEqual(events.count(('token','gear')),tokens)
        self.assertNotIn(name,g.hand)
        self.assertEqual(g.cast_log,[(3,name)])
        return events

    def test_get_lost(self):
        self.exercise('Get Lost',{'enchantment','creature'},'destroy',2)
        self.assertFalse(rules.can_target('Get Lost',SimpleNamespace(card_types={'artifact'})))

    def test_gift(self):
        self.exercise('Generous Gift',{'artifact','creature'},'destroy')
        self.assertFalse(rules.can_target('Generous Gift',SimpleNamespace(card_types={'land','creature'})))

    def test_beast(self):
        events=self.exercise('Beast Within',{'land'},'destroy')
        self.assertIn(('token','unit'),events)

    def test_resculpt(self):
        events=self.exercise('Resculpt',{'artifact','creature'},'exile')
        self.assertIn(('token','unit'),events)
        self.assertFalse(rules.can_target('Resculpt',SimpleNamespace(card_types={'enchantment'})))
