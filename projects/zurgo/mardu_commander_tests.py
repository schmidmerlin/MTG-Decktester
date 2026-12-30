import unittest
from .full_tests import table,permanent

class MarduCommanderTests(unittest.TestCase):
    def test_zurgo_remains_exiled_and_is_copied_then_returns(self):
        t=table('B4')
        z=permanent(t,'Zurgo Stormrender')
        m=permanent(t,'Mardu Siegebreaker')
        t.link_creature(m)
        self.assertEqual(t.zones.locations[t.cmd],'exile')
        self.assertEqual(t.exiled_links[m.uid],t.cmd)
        attacks=[(m,1)]
        t.after_attackers(0,attacks)
        self.assertTrue(any(t.name(x)=='Zurgo Stormrender' and x.token for x,_ in attacks))
        t.remove(m,'destroy','test',1)
        self.assertEqual(t.zones.locations[t.cmd],'battlefield')
