"""Focused integration checks for the submitted Zurgo list."""
import unittest
from .full_adapter import FullB3, FullB4, b3, b4, submitted
from .integration_cards import FELL, MALAKIR, AJANI, SEPH, ROOM, ELSPETH
from .integration_spells import SPELLS


def table(bracket='B3'):
    data, zones = submitted()
    cfg = b3.calibrated() if bracket == 'B3' else b4.High.default_config()
    cls = FullB3 if bracket == 'B3' else FullB4
    t = cls(['pilot', *(['aggro', 'stompy', 'control_combo'] if bracket == 'B3'
                         else ['board', 'control', 'board'])], 710, cfg)
    if bracket == 'B4':
        t.setup()
    t.prepare_full(data, zones['Commander'] + zones['Maindeck'])
    t.hand = []
    t.library = ['Mountain#1'] * 30
    t.active = 0
    t.players[0].turns = 4
    for p in t.players[1:]:
        p.answers.clear()
    return t


def land(t, name):
    t.land_play(name + '#1')


def mana(t, n=4):
    for color in ('Mountain', 'Plains', 'Swamp'):
        for _ in range(n):
            land(t, color)


def permanent(t, name):
    return t.create_card(name + '#1')


class FullIntegrationTests(unittest.TestCase):
    def test_all_submitted_cards_resolve(self):
        data, zones = submitted()
        for name in sorted(set(zones['Commander'] + zones['Maindeck'])):
            if 'Land' in data[name]['type_line'].split(' // ')[0] and name not in (FELL, MALAKIR):
                continue
            with self.subTest(card=name):
                t = table()
                mana(t)
                enemy = t.add(1, 'unit', 5, 5)
                enemy.mana_value = 5
                if name != 'Zurgo Stormrender':
                    t.hand = [name + '#1']
                if name in (MALAKIR, 'Clever Concealment'):
                    own = permanent(t, 'Zurgo Stormrender')
                else:
                    own = None
                mode = ('indestructible' if name == 'Boros Charm' else
                        'unblock' if name == 'Untimely Malfunction' else None)
                targets = (own,) if name == 'Clever Concealment' else ((enemy,) if mode == 'unblock' else ())
                x = 2 if name == 'Grand Crescendo' else 0
                self.assertTrue(t.cast_action(name + '#1', mode=mode, targets=targets, x=x))
                self.assertTrue(any(e['event'] == 'resolution' and e['card'] == name + '#1'
                                    and e['success'] for e in t.log))

    def test_simultaneous_zurgo_death_uses_previous_board(self):
        t = table()
        z = permanent(t, 'Zurgo Stormrender')
        token = t.token('Warrior', 1, 1, ('red',), attacking=1)[0]
        before = len(t.hand)
        t.remove_many([(z, 'destroy', 'wipe', 1), (token, 'destroy', 'wipe', 1)])
        self.assertEqual(len(t.hand), before + 1)
        self.assertIsNone(t.owner(z))

    def test_legend_copy_leaves_attacking(self):
        t = table()
        z = permanent(t, 'Zurgo Stormrender')
        before = len(t.hand)
        copies = t.copy_token(z, attacking=1)
        self.assertIsNone(t.owner(copies[0]))
        self.assertIsNotNone(t.owner(z))
        self.assertEqual(len(t.hand), before + 2)

    def test_wipe_protection_does_not_stop_wipe(self):
        t = table()
        z = permanent(t, 'Zurgo Stormrender')
        enemy = t.add(1, 'unit', 4, 4)
        t.hand = ['Flawless Maneuver#1']
        t.wipe(1, force=True)
        self.assertIsNotNone(t.owner(z))
        self.assertIsNone(t.owner(enemy))

    def test_exile_protection_and_return(self):
        t = table()
        mana(t, 2)
        z = permanent(t, 'Zurgo Stormrender')
        t.hand = ['Malakir Rebirth // Malakir Mire#1']
        self.assertTrue(t.cast_action(t.hand[0], target=z))
        self.assertTrue(t.remove(z, 'destroy', 'test', 1))
        self.assertTrue(any(x.commander for x in t.units(0)))

    def test_extra_combat(self):
        t = table()
        a = permanent(t, 'Aurelia, the Warleader')
        for p in t.players[1:]:
            p.answers.clear()
        t.combat(0)
        self.assertTrue(any(e['event'] == 'additional_combat' for e in t.log))
        self.assertIn(a.uid, t.aurelia_used)

    def test_skullclamp_death(self):
        t = table()
        gear = permanent(t, 'Skullclamp')
        token = t.token('Warrior', 1, 1)[0]
        mana(t, 1)
        t.hand = []
        t.activate_equipment()
        self.assertIsNone(t.owner(token))
        self.assertEqual(len(t.hand), 2)
        self.assertEqual(gear.attached_to, 0)

    def test_mardu_link_and_return(self):
        t = table()
        z = permanent(t, 'Zurgo Stormrender')
        m = permanent(t, 'Mardu Siegebreaker')
        self.assertIsNone(t.owner(z))
        self.assertIn(m.uid, t.exiled_links)
        t.remove(m, 'destroy', 'test', 1)
        self.assertTrue(any(x.commander for x in t.units(0)))

    def test_ajani_cat_death_transforms(self):
        t = table()
        a = permanent(t, AJANI)
        cat = next(x for x in t.units(0) if x.token)
        t.remove(cat, 'destroy', 'test', 1)
        walkers = [x for x in t.players[0].board if t.name(x) == AJANI]
        self.assertEqual(len(walkers), 1)
        self.assertEqual(walkers[0].kind, 'walker')
        self.assertIsNone(t.owner(a))

    def test_firebending_and_attack_triggers(self):
        t = table()
        permanent(t, 'Firebender Ascension')
        soldier = next(x for x in t.units(0) if x.token)
        t.after_attackers(0, [(soldier, 1)])
        self.assertIn('R', t.floating)

    def test_mana_and_full_list_prepared(self):
        t = table('B4')
        self.assertEqual(len(t.cards), 100)
        land(t, 'Blood Crypt')
        self.assertEqual(set(t.land_mana(t.lands()[0])), set('BR'))


if __name__ == '__main__':
    unittest.main()
