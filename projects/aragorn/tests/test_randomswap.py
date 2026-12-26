import unittest
from types import SimpleNamespace
from testboard_pilot import can_target, GET, RES, MARCH, GIFT, BEAST
from compact_randomswap import compact

class RandomswapTests(unittest.TestCase):
    def test_target_types(self):
        def legal(card,*types):return can_target(card,SimpleNamespace(card_types=set(types)))
        self.assertTrue(legal(GET,'artifact','creature'))
        self.assertFalse(legal(GET,'artifact'))
        self.assertTrue(legal(GET,'planeswalker'))
        self.assertTrue(legal(RES,'artifact'))
        self.assertFalse(legal(RES,'enchantment'))
        self.assertTrue(legal(MARCH,'enchantment'))
        self.assertFalse(legal(MARCH,'planeswalker'))
        self.assertFalse(legal(GIFT,'land','creature'))
        self.assertTrue(legal(BEAST,'land'))
    def test_compact_retains_play_without_draw(self):
        r=dict(outcome='win',records={'a':{'played':2},'b':{'played':None}},
               access={'b':{'origin':'extra','ordinal':12,'turn':3,'source':'Engine'}})
        self.assertEqual(compact(r)['cards'],[['a',None,2],['b',r['access']['b'],None]])
if __name__=='__main__':unittest.main()
