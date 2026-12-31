import unittest
from projects.gandalf.alpha_pilot import AlphaPilot
from projects.gandalf.mana import enters_tapped, fetch_targets, land_colors
from projects.gandalf.rules import GANDALF

def fixture():
    t=AlphaPilot(seed=31)
    t.initialize_effects()
    t.library=['Island']*12
    t.fixture_library=t.library
    t.playable_exile=[]
    t.command=True
    t.command_casts=0
    t.land_dropped=False
    t.phase='main'
    t.players[0].turns=3
    t.mana_pool=list('WURC'*15)
    return t

class AlphaTests(unittest.TestCase):
    def test_fastlands(self):
        for n,c in [('Spirebluff Canal','UR'),('Seachrome Coast','WU'),('Inspiring Vantage','RW')]:
            self.assertEqual(enters_tapped(n,['Island']*2),(False,0))
            self.assertEqual(enters_tapped(n,['Island']*3),(True,0))
            self.assertEqual(land_colors(n,[]),set(c))
    def test_surveil_fetch(self):
        for n,fetch in [('Meticulous Archive','Polluted Delta'),('Elegant Parlor','Arid Mesa')]:
            t=fixture()
            t.library[:]=['Island',n]
            self.assertEqual(set(fetch_targets(fetch,t.library)), {n}|({'Island'} if fetch=='Polluted Delta' else set()))
            t.library.remove('Island')
            t.library.insert(0,'Stock Up')
            self.assertTrue(t.play_land_face(fetch))
            p=t.own_lands()[0]
            self.assertEqual(t.land_name(p),n)
            self.assertTrue(p.tapped)
            self.assertTrue(any(e['event']=='surveil' for e in t.log))
    def test_mystic_cast_not_resolution(self):
        t=fixture()
        t.put('Murmuring Mystic')
        t.queue_all_cast_triggers('Stock Up')
        t.resolve_gandalf_triggers()
        self.assertTrue(any('flying' in p.traits for p in t.units(0)))
    def test_rift_free_never_overloads(self):
        t=fixture()
        a=t.put('Balmor, Battlemage Captain')
        t.hand=['Cyclonic Rift']
        self.assertIsNone(t.plan_spell('Cyclonic Rift'))
        self.assertFalse(t.cast_from_hand('Cyclonic Rift',free=True))
    def test_winds_overload_plan_has_no_targets(self):
        t=fixture()
        self.assertIsNone(t.plan_spell('Winds of Abandon'))
        t._alpha_overload='Winds of Abandon'
        plan=t.plan_spell('Winds of Abandon')
        self.assertEqual(plan.modes,('overload',))
        self.assertFalse(plan.targets)
    def test_farewell_modes(self):
        t=fixture()
        self.assertIsNone(t.plan_spell('Farewell'))
        from projects.gandalf.spell_policy import Plan
        t.resolve_spell('Farewell',Plan('Farewell',modes=('creature',)))
        self.assertFalse(t.units(0))
    def test_free_cost_does_not_use_overload(self):
        t=fixture()
        t.hand=['Winds of Abandon']
        self.assertFalse(t.cast_from_hand('Winds of Abandon',free=True))
