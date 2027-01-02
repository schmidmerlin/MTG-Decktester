"""Focused B4 game-path tests for newly added randomswap candidates."""
import json
import unittest
from pathlib import Path
from projects.zurgo import run_current_main_n500 as base
from projects.zurgo.randomswap_rules import RandomswapPilot
from projects.zurgo.sideboard_path_tests import mana, permanent

HERE = Path(__file__).parent
EXTRA = json.loads((HERE/'randomswap_candidates.json').read_text())


def table(*names):
    base.init()
    engine = base.gc.engine
    engine.DATA.update(EXTRA)
    deck = json.loads((HERE/'results/2027-01-02-b4-zulaport-baseline-n1000/manifest.json').read_text())['deck']
    for n in names:
        if n not in deck:
            deck[0] = n
            # Replace distinct slots, preserving all supplied names.
            break
    deck = [n for n in deck if n not in names]
    originals = json.loads((HERE/'results/2027-01-02-b4-zulaport-baseline-n1000/manifest.json').read_text())['deck']
    fillers = [n for n in originals if n not in names]
    deck = list(names) + fillers[:99-len(names)]
    cfg=engine.b4.High.default_config()
    t=RandomswapPilot(['pilot','board','control','board'],710,cfg)
    t.setup();t.prepare_sideboard(engine.DATA,[engine.COMMANDER,*deck])
    t.hand=[];t.active=0;t.phase='main';t.players[0].turns=4
    for p in t.players[1:]:p.answers.clear()
    return t


class RandomswapTests(unittest.TestCase):
    def test_vampire_ignores_itself_and_large_creatures(self):
        t=table('Welcoming Vampire')
        before=len(t.hand)
        permanent(t,'Welcoming Vampire')
        self.assertEqual(len(t.hand),before)
        t.token('Giant',3,3)
        self.assertEqual(len(t.hand),before)
        t.token('Knight',2,2)
        self.assertEqual(len(t.hand),before+1)

    def test_vampire_triggers_on_opponents_turn(self):
        t=table('Welcoming Vampire')
        permanent(t,'Welcoming Vampire')
        t.token('Warrior',1,1)
        before=len(t.hand)
        t.start(1)
        t.token('Warrior',1,1,amount=2)
        self.assertEqual(len(t.hand),before+1)

    def test_vampire_deployed_before_affordable_small_creature(self):
        t=table('Welcoming Vampire','Esper Sentinel')
        mana(t)
        t.hand=['Welcoming Vampire#1','Esper Sentinel#1']
        t.play_main(allow_land=False)
        casts=[e['card'] for e in t.log if e['event']=='cast']
        self.assertLess(casts.index('Welcoming Vampire#1'),casts.index('Esper Sentinel#1'))

    def test_vampire_once_per_turn_and_reset(self):
        t=table('Welcoming Vampire')
        permanent(t,'Welcoming Vampire')
        before=len(t.hand)
        t.token('Warrior',1,1,amount=3)
        t.token('Warrior',1,1)
        self.assertEqual(len(t.hand),before+1)
        t.reset_turn()
        t.token('Warrior',1,1)
        self.assertEqual(len(t.hand),before+2)

    def test_kira_buff_and_entry_attacking(self):
        t=table('Kira Nerys, Firebrand')
        k=permanent(t,'Kira Nerys, Firebrand')
        self.assertIn('trample',k.traits)
        t.swap_attacks=[(k,1)]
        t.attacking[k.uid]=1
        x=t.token('Warrior',1,1)[0]
        self.assertTrue(x.tapped)
        self.assertIn(x.uid,t.attacking)
        self.assertEqual((x.power,x.tough),(2,2))
        self.assertIn((x,t.attacking[x.uid]),t.swap_attacks)

    def test_goldnight_team_pump(self):
        t=table('Goldnight Commander')
        g=permanent(t,'Goldnight Commander')
        x=t.token('Warrior',1,1,amount=2)
        self.assertEqual((g.power,g.tough),(4,4))
        self.assertEqual([(u.power,u.tough) for u in x],[(3,3),(3,3)])

    def test_winota_looks_six_and_enters_attacking(self):
        t=table('Winota, Joiner of Forces','Adeline, Resplendent Cathar')
        w=permanent(t,'Winota, Joiner of Forces')
        key='Adeline, Resplendent Cathar#1'
        t.library.remove(key);t.library.append(key)
        t.swap_attacks=[]
        t.winota_resolve(1)
        x=next(x for x in t.units(0) if t.name(x)=='Adeline, Resplendent Cathar')
        self.assertTrue(x.tapped)
        self.assertIn(x.uid,t.attacking)
        self.assertIn('indestructible',x.traits)

    def test_alesha_returns_only_small_creatures_for_mana(self):
        t=table('Alesha, Who Smiles at Death','Esper Sentinel')
        permanent(t,'Alesha, Who Smiles at Death')
        key='Esper Sentinel#1'
        t.library.remove(key);t.zones.move(key,'graveyard')
        t.swap_attacks=[]
        self.assertIn(key,t.alesha_choices())
        t.alesha_resolve(key)
        self.assertEqual(t.zones.locations[key],'battlefield')
        x=next(x for x in t.units(0) if t.name(x)=='Esper Sentinel')
        self.assertIn(x.uid,t.attacking)

    def test_mardu_attack_and_sacrifice(self):
        t=table('Mardu Ascendancy','Alesha, Who Smiles at Death')
        s=permanent(t,'Mardu Ascendancy')
        a=permanent(t,'Alesha, Who Smiles at Death')
        b=t.add(1,'unit',3,3)
        t.after_blocks(0,[(a,1)],{a.uid:[b]})
        self.assertIsNone(t.owner(s))
        self.assertEqual(a.tough,5)

    def test_declared_attacks_trigger_winota_and_mardu(self):
        t=table('Winota, Joiner of Forces','Mardu Ascendancy','Adeline, Resplendent Cathar')
        permanent(t,'Winota, Joiner of Forces')
        permanent(t,'Mardu Ascendancy')
        key='Adeline, Resplendent Cathar#1'
        t.library.remove(key);t.library.append(key)
        attacker=t.token('Warrior',2,2,types=('Warrior',))[0]
        attacks=[(attacker,1)]
        t.after_attackers(0,attacks)
        self.assertTrue(any('Human' in getattr(x,'subtypes',()) for x,_ in attacks))
        self.assertFalse(any(t.name(x)=='@Goblin' for x,_ in attacks))
        self.assertEqual(sum(e['event']=='winota_hit' for e in t.log),1)

    def test_alesha_declared_attack_uses_graveyard_and_mana(self):
        t=table('Alesha, Who Smiles at Death','Esper Sentinel')
        a=permanent(t,'Alesha, Who Smiles at Death')
        mana(t)
        key='Esper Sentinel#1'
        t.library.remove(key);t.zones.move(key,'graveyard')
        attacks=[(a,1)]
        t.after_attackers(0,attacks)
        self.assertEqual(t.zones.locations[key],'battlefield')
        self.assertTrue(any(t.name(x)=='Esper Sentinel' for x,_ in attacks))

    def test_mardu_nontoken_attack_creates_goblin(self):
        t=table('Mardu Ascendancy','Alesha, Who Smiles at Death')
        permanent(t,'Mardu Ascendancy')
        a=permanent(t,'Alesha, Who Smiles at Death')
        attacks=[(a,1)]
        t.after_attackers(0,attacks)
        self.assertTrue(any('Goblin' in getattr(x,'subtypes',()) for x,_ in attacks))

    def test_existing_candidates_have_live_cast_paths(self):
        for n in ('Mirkwood Bats','Impact Tremors','Warren Soultrader','Ranger-Captain of Eos',
                  'Mayhem Devil','Clever Concealment','Yawgmoth, Thran Physician','Mondrak, Glory Dominus'):
            with self.subTest(card=n):
                t=table(n)
                self.assertIsNotNone(permanent(t,n)) if n not in ('Clever Concealment',) else None
                if n=='Clever Concealment':
                    mana(t);t.hand=[n+'#1'];self.assertTrue(t.cast_action(n+'#1'))
