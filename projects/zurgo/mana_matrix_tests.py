"""Deterministic checks on the actual Zurgo B4 mana experiment path."""
import json
import unittest
from pathlib import Path
from .mana_matrix_rules import ManaMatrixB4
from .review_adapter import submitted
from .sideboard_preflight import load_pool
from .playable_adapter import b4
from .review_mana import FETCH, TYPES

HERE=Path(__file__).parent/'experiments/mana-matrix'

def fixture(*names, seat=0):
    data,_=submitted()
    _,_,_,extra=load_pool();data.update(extra)
    data.update(json.loads((HERE/'oracle.json').read_text()))
    cfg=json.loads((HERE.parent/'b4-36-retest-pool/list.json').read_text())
    deck=list(cfg['maindeck'])
    for n in names:
        if n not in deck:
            deck[deck.index(next(x for x in deck if x not in names))]=n
    t=ManaMatrixB4(['pilot','board','control','board'],710,b4.High.default_config())
    t.setup();t.starting_seat=seat
    t.prepare_sideboard(data,['Zurgo Stormrender',*deck])
    for k in t.hand:
        t.library.append(k);t.zones.move(k,'library')
    t.hand.clear();t.active=0;t.phase='main';t.players[0].turns=1
    for p in t.players[1:]:p.answers.clear()
    return t

def take(t,n):
    k=next(k for k in t.library if t.cards[k]['name']==n)
    t.library.remove(k);t.hand.append(k);t.zones.move(k,'hand')
    return k

def land(t,n):
    k=take(t,n)
    if not t.land_play(k):raise AssertionError(n)
    if k in t.hand:t.hand.remove(k)
    return k

class ManaMatrixTests(unittest.TestCase):
    def test_pool_metadata(self):
        pool=json.loads((HERE/'pool.json').read_text())
        data=json.loads((HERE/'oracle.json').read_text())
        self.assertEqual(set(data),set(pool['lands']+pool['mana']))
        for n,c in data.items():
            self.assertEqual(c['name'],n)
            self.assertEqual(c['legalities']['commander'],'legal')
            self.assertLessEqual(set(c['color_identity']),set('WBR'))

    def test_untapped_and_conditional_lands(self):
        for n,colors,tapped in [('Starting Town','CWBR',False),('Ancient Tomb','CC',False),
            ('Badlands','BR',False),('Plateau','RW',False),('Scrubland','WB',False),
            ('Nomad Outpost','RWB',True),('Bojuka Bog','B',True),
            ('Elegant Parlor','RW',True),('Raucous Theater','BR',True),
            ('Shattered Sanctum','WB',True),('Sundown Pass','RW',True),
            ('Turbulent Moor','WB',True),('Turbulent Steppe','RW',True),
            ('Dalkovan Encampment','W',True),('Vault of the Archangel','C',False)]:
            with self.subTest(n=n):
                t=fixture(n);land(t,n)
                x=next(x for x in t.lands() if t.name(x)==n)
                self.assertEqual(x.tapped,tapped)
                opts=t.land_mana(x)
                self.assertEqual(set(''.join(opts)),set(colors))

    def test_land_thresholds(self):
        t=fixture('Starting Town','Shattered Sanctum','Dalkovan Encampment')
        land(t,'Swamp');land(t,'Mountain');land(t,'Shattered Sanctum')
        x=next(x for x in t.lands() if t.name(x)=='Shattered Sanctum')
        self.assertFalse(x.tapped)
        land(t,'Dalkovan Encampment')
        x=next(x for x in t.lands() if t.name(x)=='Dalkovan Encampment')
        self.assertFalse(x.tapped)
        t.players[0].turns=4;land(t,'Starting Town')
        self.assertTrue(next(x for x in t.lands() if t.name(x)=='Starting Town').tapped)

    def test_fetches(self):
        for n in ('Wooded Foothills','Verdant Catacombs','Windswept Heath',
                  'Flooded Strand','Scalding Tarn','Polluted Delta'):
            with self.subTest(n=n):
                t=fixture(n);before=t.players[0].life
                k=land(t,n)
                self.assertEqual(t.zones.locations[k],'graveyard')
                fetched=t.name(t.lands()[0])
                shock=fetched in ('Blood Crypt','Godless Shrine','Sacred Foundry')
                self.assertEqual(t.players[0].life,before-1-(2 if shock else 0))
                self.assertTrue(any(set(TYPES.get(t.name(x),())) & set(FETCH[n]) for x in t.lands()))

    def test_tomb_and_town_payment(self):
        t=fixture('Ancient Tomb','Starting Town')
        land(t,'Ancient Tomb');land(t,'Starting Town')
        life=t.players[0].life
        self.assertTrue(t.pay_mana('{2}'))
        self.assertEqual(t.players[0].life,life-2)
        self.assertTrue(t.pay_mana('{B}'))
        self.assertEqual(t.players[0].life,life-3)

    def test_petal_cast_and_sacrifice(self):
        t=fixture('Lotus Petal');k=take(t,'Lotus Petal')
        self.assertTrue(t.cast_action(k))
        self.assertTrue(t.pay_mana('{B}'))
        self.assertEqual(t.zones.locations[k],'graveyard')

    def test_mox_and_guide_game_paths(self):
        t=fixture('Mox Diamond','Mox Amber','Mox Opal','Chrome Mox','Simian Spirit Guide')
        land(t,'Swamp')
        k=take(t,'Mox Diamond')
        self.assertTrue(t.cast_action(k))
        self.assertEqual(t.zones.locations[k],'graveyard')
        k=take(t,'Mox Amber')
        self.assertTrue(t.cast_action(k))
        amber=next(x for x in t.players[0].board if t.name(x)=='Mox Amber')
        self.assertFalse(any(x is amber for x,_ in t.mana_sources()))
        k=take(t,'Mox Opal')
        self.assertTrue(t.cast_action(k))
        opal=next(x for x in t.players[0].board if t.name(x)=='Mox Opal')
        self.assertFalse(any(x is opal for x,_ in t.mana_sources()))
        k=take(t,'Chrome Mox')
        take(t,'Simian Spirit Guide')
        self.assertTrue(t.cast_action(k))
        chrome=next(x for x in t.players[0].board if t.name(x)=='Chrome Mox')
        self.assertEqual(set(chrome.imprint_colors),{'R'})
        self.assertTrue(t.pay_mana('{R}'))

    def test_guide_unlocks_spell(self):
        t=fixture('Simian Spirit Guide')
        # The extra test spell is part of the submitted sideboard snapshot.
        # Supply two lands and require the Guide for the red pip.
        land(t,'Plains');land(t,'Swamp')
        guide=take(t,'Simian Spirit Guide')
        spell=next(k for k in t.library if t.cards[k]['name'] not in ('Simian Spirit Guide',)
                   and t.cards[k]['kind']!='land' and t.cards[k]['cost']==3
                   and '{R}' in (t.carddata[t.cards[k]['name']].get('mana_cost') or '')
                   and '{B}' not in (t.carddata[t.cards[k]['name']].get('mana_cost') or ''))
        t.library.remove(spell);t.hand.append(spell);t.zones.move(spell,'hand')
        t.play_main(False)
        self.assertEqual(t.zones.locations[guide],'exile')

    def test_surveillance_and_graveyard_exile(self):
        for n in ('Elegant Parlor','Raucous Theater'):
            t=fixture(n)
            land(t,n)
            self.assertTrue(any(e['event']=='surveil' for e in t.log))
        t=fixture('Bojuka Bog')
        card=t.opponent_card('test graveyard card',1,colors={'B'},types=('Creature',),zone='graveyard')
        land(t,'Bojuka Bog')
        self.assertEqual(card.zone,'exile')

    def test_vault_activation_and_expiration(self):
        t=fixture('Vault of the Archangel')
        land(t,'Vault of the Archangel')
        for n in ('Plains','Swamp','Mountain','Plains','Swamp'):
            land(t,n)
        u=t.add(0,'unit',2,2);u.entered=0
        t.play_main(False)
        self.assertIn('lifelink',u.traits)
        self.assertIn('deathtouch',u.traits)
        t.finish()
        self.assertNotIn('lifelink',u.traits)

    def test_dalkovan_attack_creates_delayed_tokens(self):
        t=fixture('Dalkovan Encampment')
        land(t,'Swamp');land(t,'Dalkovan Encampment')
        for n in ('Plains','Mountain','Swamp'):
            land(t,n)
        u=t.add(0,'unit',2,2);u.entered=0
        t.play_main(False)
        enc=next(x for x in t.lands() if t.name(x)=='Dalkovan Encampment')
        self.assertTrue(getattr(enc,'dalkovan_active',False))
        before=sum(x.token for x in t.units(0))
        t.combat(0)
        self.assertGreaterEqual(sum(x.token for x in t.units(0)),before+2)
        t.finish()
        self.assertFalse(getattr(enc,'dalkovan_active',False))

    def test_guide_can_also_be_cast_as_creature(self):
        t=fixture('Simian Spirit Guide')
        for n in ('Mountain','Plains','Swamp'):
            land(t,n)
        k=take(t,'Simian Spirit Guide')
        self.assertTrue(t.cast_action(k))
        u=next(x for x in t.units(0) if t.name(x)=='Simian Spirit Guide')
        self.assertEqual((u.power,u.tough),(2,2))

    def test_caverns_opening(self):
        t=fixture('Gemstone Caverns')
        # Opening placement is tested with a fixed seed and seat below.
        self.assertEqual(t.land_mana(next(iter(t.lands()),None)) if t.lands() else (),())
        data,_=submitted();_,_,_,extra=load_pool();data.update(extra)
        data.update(json.loads((HERE/'oracle.json').read_text()))
        cfg=json.loads((HERE.parent/'b4-36-retest-pool/list.json').read_text())
        deck=[('Gemstone Caverns' if n=='Minas Tirith' else n) for n in cfg['maindeck']]
        seen=False
        for seed in range(100):
            p=ManaMatrixB4(['pilot','board','control','board'],seed,b4.High.default_config())
            p.setup();p.starting_seat=1;p.prepare_sideboard(data,['Zurgo Stormrender',*deck])
            for x in p.lands():
                if p.name(x)=='Gemstone Caverns':
                    self.assertTrue(x.luck);self.assertEqual(set(p.land_mana(x)),set('WBR'))
                    seen=True;break
            if seen:break
        self.assertTrue(seen)

if __name__=='__main__':unittest.main()
