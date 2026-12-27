import unittest
from collections import Counter
from unittest.mock import patch
import run_accepted_exploratory as r
import testboard_pilot as rules


class ExtraRemovalTests(unittest.TestCase):
    def test_march_exiles_white_to_reduce_generic(self):
        four=r.base.engine.common.Four;original=four.__init__;seen=[]
        def setup(t,*args,**kwargs):
            original(t,*args,**kwargs);g=t.g
            g.hand=[rules.MARCH,'Swords to Plowshares']
            g.pool=['W'];g.floats=[Counter()]
            plan,exiles=rules.march_payment(g,2)
            self.assertIsNotNone(plan);self.assertEqual(exiles,['Swords to Plowshares'])
            seen.append(True)
        four.__init__=setup
        try:
            result=r.base.engine.task(('B4',dict(id=0,removed=[],added=[]),12036))
            self.assertNotEqual(result['outcome'],'error',result.get('error'))
            self.assertTrue(seen)
        finally:four.__init__=original

    def test_chaos_shuffles_and_replaces(self):
        four=r.base.engine.common.Four;original=four.__init__;seen=[]
        def setup(t,*args,**kwargs):
            original(t,*args,**kwargs);g=t.g
            x=t.add(1,'unit',3,3,('indestructible',))
            g.hand=[rules.CHAOS];g.pool.extend('RCC');g.floats.extend(Counter() for _ in range(3))
            with patch.object(t.r,'random',return_value=0.5):
                __import__('bridge').Adapter.spot(t,x)
            self.assertIsNone(t.owner(x))
            self.assertEqual(len(t.units(1)),1)
            seen.append(True)
        four.__init__=setup
        try:
            result=r.base.engine.task(('B4',dict(id=0,removed=[],added=[]),12037))
            self.assertNotEqual(result['outcome'],'error',result.get('error'))
            self.assertTrue(seen)
        finally:four.__init__=original
