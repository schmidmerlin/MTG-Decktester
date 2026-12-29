"""Executable checks for reviewed components on the Lab table."""
import unittest
from collections import Counter
from .review_adapter import (ReviewB3, b3, diagnostic_game, submitted,
                             submitted_preflight, records, SUPPORTED, ROCKS)

Z = 'Zurgo Stormrender'


def make_table():
    data, _ = submitted()
    names = [Z] + ['Mountain'] * 30 + ['Plains'] * 30 + ['Swamp'] * 39
    t = ReviewB3(['pilot', 'aggro', 'stompy', 'control_combo'], 710, b3.calibrated())
    t.prepare_review(data, names)
    t.cards.update(records(data, sorted(set(SUPPORTED) & set(data))))
    t.hand = []
    t.library = ['Mountain#1'] * 20
    t.players[0].turns = 4
    t.active = 0
    return t


def add_land(t, name):
    t.land_play(name + '#1')


def add_card(t, name):
    return t.create_card(name + '#1')


class ReviewTests(unittest.TestCase):
    def test_submitted_is_blocked_without_mutation(self):
        _, zones = submitted()
        self.assertEqual(len(zones['Maindeck']), 99)
        with self.assertRaisesRegex(ValueError, 'Unsupported Zurgo cards'):
            submitted_preflight()

    def test_fetch_targets_and_shock(self):
        t = make_table()
        t.library = ['Blood Crypt#1', 'Plains#1']
        self.assertTrue(t.land_play('Arid Mesa#1'))
        self.assertEqual([t.name(x) for x in t.lands()], ['Blood Crypt'])
        self.assertEqual(t.players[0].life, 37)
        self.assertEqual(set(t.land_mana(t.lands()[0])), set('BR'))
        self.assertNotIn('Blood Crypt#1', t.library)

    def test_conditional_and_pool(self):
        t = make_table()
        add_land(t, 'Blazemire Verge')
        add_land(t, 'Reflecting Pool')
        self.assertEqual(set(t.land_mana(t.lands()[0])), {'B'})
        self.assertEqual(set(t.land_mana(t.lands()[1])), {'B'})
        add_land(t, 'Mountain')
        self.assertEqual(set(t.land_mana(t.lands()[0])), set('BR'))
        self.assertEqual(set(t.land_mana(t.lands()[1])), set('BR'))

    def test_rocks_and_payment(self):
        for n in ROCKS:
            with self.subTest(card=n):
                t = make_table()
                for land in ('Mountain', 'Plains', 'Swamp'):
                    add_land(t, land)
                t.hand = [n + '#1']
                self.assertTrue(t.cast_card(n + '#1'))
                self.assertTrue(t.has_card(n))
                self.assertIsNotNone(t.mana_plan('{1}'))
                self.assertTrue(t.pay_mana('{1}'))
                self.assertEqual(t.players[0].mana, 3 if n == 'Sol Ring' else 1)

    def test_talisman_pain_and_tax(self):
        t = make_table()
        add_land(t, 'Mountain')
        add_card(t, 'Talisman of Hierarchy')
        self.assertTrue(t.pay_mana('{W}'))
        self.assertEqual(t.players[0].life, 39)
        self.assertIsNone(t.mana_plan('{W}{B}'))
        t = make_table()
        for n in ('Mountain', 'Plains', 'Swamp'):
            add_land(t, n)
        self.assertTrue(t.cast_card(t.cmd))
        self.assertEqual(t.players[0].cmd_casts, 1)
        self.assertTrue(t.remove(t.units(0)[0], 'destroy', 'test', 1))
        self.assertFalse(t.cast_card(t.cmd))
        self.assertIsNone(t.mana_plan('{R}{W}{B}', 2))

    def test_mobilize_draw_and_delayed_drain(self):
        t = make_table()
        z = add_card(t, Z)
        attacks = [(z, 1)]
        t.after_attackers(0, attacks)
        token = attacks[1][0]
        self.assertTrue(token.tapped)
        before = len(t.hand)
        t.remove(token, 'sacrifice', 'test', 0)
        self.assertEqual(len(t.hand), before + 1)
        t.after_attackers(0, [(z, 2)])
        t.attacking.clear()
        before = [p.life for p in t.players]
        for x in list(t.units(0)):
            if getattr(x, 'delayed', False):
                t.remove(x, 'sacrifice', 'end', 0)
        self.assertEqual([p.life for p in t.players], [before[0], *[v-1 for v in before[1:]]])

    def test_attack_multipliers_and_no_token_attack_trigger(self):
        t = make_table()
        z = add_card(t, Z)
        add_card(t, 'Isshin, Two Heavens as One')
        add_card(t, 'Mondrak, Glory Dominus')
        attacks = [(z, 1)]
        t.after_attackers(0, attacks)
        self.assertEqual(len(attacks), 5)
        self.assertEqual(len(t.attacking), 5)

    def test_adeline_and_anim(self):
        t = make_table()
        a = add_card(t, 'Adeline, Resplendent Cathar')
        anim = add_card(t, 'Anim Pakal, Thousandth Moon')
        attacks = [(a, 1)]
        t.after_attackers(0, attacks)
        self.assertEqual(len(attacks), 5)
        self.assertEqual(a.power, 6)
        self.assertEqual(anim.plus_counters, 1)

    def test_enter_triggers_and_doubling(self):
        t = make_table()
        add_card(t, 'Mondrak, Glory Dominus')
        add_card(t, 'General Kreat, the Boltbringer')
        add_card(t, 'Elas il-Kor, Sadistic Pilgrim')
        life = [p.life for p in t.players]
        t.token('Human', 1, 1)
        self.assertEqual(t.players[0].life, life[0] + 2)
        self.assertEqual(t.players[1].life, life[1] - 2)

    def test_sacrifice_outlet_and_death(self):
        t = make_table()
        add_card(t, 'Pitiless Plunderer')
        add_card(t, 'Mayhem Devil')
        altar = add_card(t, "Ashnod's Altar")
        victim = t.token('Warrior', 1, 1)[0]
        t.attacking[victim.uid] = 1
        add_card(t, Z)
        life = t.players[1].life
        self.assertTrue(t.sacrifice(altar, victim))
        self.assertEqual(t.floating, list('CC'))
        self.assertEqual(t.players[1].life, life - 1)
        self.assertTrue(any(t.name(x) == '@Treasure' for x in t.players[0].board))
        self.assertTrue(any(e['event'] == 'zurgo_trigger' and e['mode'] == 'draw' for e in t.log))

    def test_recon_and_protection(self):
        t = make_table()
        add_card(t, 'Reconnaissance')
        add_card(t, 'Dolmen Gate')
        z = add_card(t, Z)
        z.tapped = True
        t.attacking[z.uid] = 1
        self.assertTrue(t.prevent_unit_damage(z, None))
        self.assertTrue(t.recon(z))
        self.assertFalse(z.tapped)
        self.assertFalse(t.prevent_unit_damage(z, None))
        self.assertFalse(t.recon(z))

    def test_static_and_opponent_response(self):
        t = make_table()
        z = add_card(t, Z)
        add_card(t, 'Rising of the Day')
        add_card(t, "Warleader's Call")
        self.assertEqual((z.power, z.tough), (5, 4))
        self.assertIn('haste', z.traits)
        add_card(t, 'Voice of Victory')
        t.players[1].answers['counter'] = 1
        t.players[1].mana = 3
        self.assertFalse(t.answer(1, 'counter', 'commander'))

    def test_opponent_counters_commander_in_turn(self):
        from profile_answers import S
        t = make_table()
        for color in ('Mountain', 'Plains', 'Swamp'):
            add_land(t, color)
        for p in t.players[1:]:
            p.answers.clear()
            p.response_pool = []
        opponent = t.players[1]
        opponent.response_pool = [dict(kind='counter', spell=S('Counterspell', 2, 'counter'),
                                       pos=1, used=False)]
        opponent.mana = 2
        t.refresh_answers(1)
        t.own_turn()
        self.assertEqual(t.players[0].cmd_casts, 1)
        self.assertFalse(any(x.commander for x in t.units(0)))
        self.assertTrue(opponent.response_pool[0]['used'])
        self.assertTrue(any(e['event'] == 'opponent_spell' and e['name'] == 'Counterspell'
                            for e in t.log))
        self.assertTrue(any(e['event'] == 'resolution' and e['card'] == t.cmd
                            and not e['success'] for e in t.log))

    def test_outlet_variants(self):
        for name in ("Ashnod's Altar", 'Phyrexian Altar', 'Goblin Bombardment',
                     'Viscera Seer', 'Warren Soultrader', 'Ainok Strike Leader'):
            with self.subTest(outlet=name):
                t = make_table()
                outlet = add_card(t, name)
                victim = outlet if name == 'Ainok Strike Leader' else t.token('Warrior', 1, 1)[0]
                survivor = t.token('Human', 1, 1)[0]
                before = t.players[0].life
                self.assertTrue(t.sacrifice(outlet, victim, color='R'))
                self.assertIsNone(t.owner(victim))
                if name == "Ashnod's Altar":
                    self.assertEqual(t.floating, list('CC'))
                elif name == 'Phyrexian Altar':
                    self.assertEqual(t.floating, ['R'])
                elif name == 'Goblin Bombardment':
                    self.assertEqual(t.players[1].life, 39)
                elif name == 'Warren Soultrader':
                    self.assertEqual(t.players[0].life, before - 1)
                    self.assertTrue(any(t.name(x) == '@Treasure' for x in t.players[0].board))
                elif name == 'Ainok Strike Leader':
                    self.assertEqual(survivor.shield, 'indestructible')
        t = make_table()
        warren = add_card(t, 'Warren Soultrader')
        self.assertFalse(t.sacrifice(warren, warren))

    def test_static_power_and_damage(self):
        t = make_table()
        p = add_card(t, 'Purphoros, God of the Forge')
        self.assertEqual(p.kind, 'engine')
        add_card(t, 'Delney, Streetwise Lookout')
        small = add_card(t, 'Stadium Headliner')
        self.assertEqual(t.trigger_count(small), 2)
        big_blocker = t.add(1, 'unit', 3, 3)
        self.assertFalse(t.can_block(small, big_blocker))
        life = t.players[1].life
        t.token('Human', 1, 1)
        self.assertEqual(t.players[1].life, life - 2)

    def test_attack_payloads(self):
        cases = [('Stadium Headliner', 1), ('Voice of Victory', 2),
                 ('Ainok Strike Leader', 3), ('Arabella, Abandoned Doll', 0)]
        for name, count in cases:
            with self.subTest(card=name):
                t = make_table()
                source = add_card(t, name)
                attacks = [(source, 1)]
                life = t.players[0].life
                t.after_attackers(0, attacks)
                self.assertEqual(len(attacks), 1 + count)
                if name == 'Arabella, Abandoned Doll':
                    self.assertEqual(t.players[0].life, life + 1)
        t = make_table()
        ainok = add_card(t, 'Ainok Strike Leader')
        z = add_card(t, Z)
        attacks = [(z, 1)]
        t.after_attackers(0, attacks)
        self.assertEqual(len(attacks), 5)
        self.assertIsNotNone(t.owner(ainok))

    def test_each_diagnostic_land_played_in_turn(self):
        from .review_adapter import kind
        data, _ = submitted()
        for name in sorted(set(data) & SUPPORTED):
            if kind(name, data[name]) != 'land':
                continue
            with self.subTest(card=name):
                t = make_table()
                t.library = ['Mountain#1', 'Plains#1', 'Swamp#1', 'Sol Ring#1']
                t.hand = [name + '#1']
                t.own_turn()
                self.assertTrue(any(e['event'] in ('land', 'fetch') and
                                    e.get('card') == name + ('#1' if e['event'] == 'land' else '')
                                    for e in t.log))

    def test_combat_window_uses_outlet_before_recon(self):
        t = make_table()
        for p in t.players[1:]:
            p.answers.clear()
        z = add_card(t, Z)
        z.entered = 0
        add_card(t, 'Goblin Bombardment')
        add_card(t, 'Reconnaissance')
        t.combat(0)
        self.assertTrue(any(e['event'] == 'zurgo_trigger' and e['mode'] == 'draw'
                            for e in t.log))
        self.assertTrue(any(e['event'] == 'reconnaissance' for e in t.log))
        self.assertFalse(z.tapped)

    def test_commander_tax_paid_on_second_cast(self):
        t = make_table()
        for color in ('Mountain', 'Plains', 'Swamp', 'Mountain', 'Plains', 'Swamp', 'Mountain', 'Plains'):
            add_land(t, color)
        for p in t.players[1:]:
            p.answers.clear()
        self.assertTrue(t.cast_card(t.cmd))
        t.remove(next(x for x in t.units(0) if x.commander), 'destroy', 'test', 1)
        self.assertTrue(t.cast_card(t.cmd))
        casts = [e for e in t.log if e['event'] == 'cast' and e['card'] == t.cmd]
        self.assertEqual([e['tax'] for e in casts], [0, 2])
        self.assertEqual(t.players[0].mana, 0)

    def test_every_diagnostic_spell_cast_in_turn(self):
        data, _ = submitted()
        from .review_adapter import kind
        for name in sorted(set(data) & SUPPORTED):
            if kind(name, data[name]) == 'land':
                continue
            with self.subTest(card=name):
                t = make_table()
                for player in t.players[1:]:
                    player.answers.clear()
                for color in ('Mountain', 'Plains', 'Swamp'):
                    for _ in range(4):
                        add_land(t, color)
                t.add(1, 'unit', 5, 5)
                if name != Z:
                    t.hand = [name + '#1']
                t.own_turn()
                self.assertTrue(any(e['event'] == 'cast' and e['card'] == name + '#1'
                                    for e in t.log))
                self.assertTrue(any(e['event'] == 'resolution' and e['card'] == name + '#1'
                                    and e['success'] for e in t.log))

    def test_removal_modes_and_life(self):
        from .review_adapter import SPELLS
        for name in SPELLS:
            with self.subTest(card=name):
                t = make_table()
                for color in ('Mountain', 'Plains', 'Swamp'):
                    add_land(t, color)
                enemy = t.add(1, 'unit', 4, 4)
                t.hand = [name + '#1']
                self.assertTrue(t.cast_card(name + '#1'))
                self.assertIsNone(t.owner(enemy))
                if name == 'Swords to Plowshares':
                    self.assertEqual(t.players[1].life, 44)
                elif name == 'Path to Exile':
                    self.assertEqual(t.players[1].lands, 1)
                elif name == 'Anguished Unmaking':
                    self.assertEqual(t.players[0].life, 37)
                elif name == 'Dire Tactics':
                    self.assertEqual(t.players[0].life, 36)

    def test_greaves_equip_and_targeting(self):
        t = make_table()
        z = add_card(t, Z)
        gear = add_card(t, 'Lightning Greaves')
        t.equip_greaves()
        self.assertEqual(gear.attached_to, z.uid)
        self.assertIn('haste', z.traits)
        self.assertFalse(t.legal(z, 'exile', 1))
        t.equip_greaves()
        self.assertEqual(gear.attached_to, z.uid)

    def test_treasure_mana_is_consumed(self):
        t = make_table()
        token = t.treasure()[0]
        self.assertTrue(t.pay_mana('{B}'))
        self.assertIsNone(t.owner(token))
        self.assertIsNone(t.mana_plan('{B}'))

    def test_belladonna_and_mardu_mode(self):
        t = make_table()
        add_card(t, 'Belladonna Took')
        add_card(t, 'Windcrag Siege')
        z = add_card(t, Z)
        life = t.players[0].life
        before = len(t.hand)
        t.token('Human', 1, 1)
        t.token('Human', 1, 1)
        t.token('Human', 1, 1)
        self.assertEqual(t.players[0].life, life + 1)
        self.assertEqual(len(t.hand), before + 1)
        self.assertTrue(all(x.plus_counters == 1 for x in t.units(0)))
        attacks = [(z, 1)]
        t.after_attackers(0, attacks)
        self.assertEqual(len(attacks), 3)

    def test_soldier_and_goblin_triggers(self):
        t = make_table()
        myrel = add_card(t, 'Myrel, Shield of Argive')
        kreat = add_card(t, 'General Kreat, the Boltbringer')
        attacks = [(myrel, 1), (kreat, 2)]
        t.after_attackers(0, attacks)
        self.assertEqual(len(attacks), 3)
        soldiers = [x for x in t.units(0) if 'Soldier' in getattr(x, 'subtypes', set()) and x.token]
        self.assertEqual(len(soldiers), 2)
        self.assertTrue(all(not x.tapped for x in soldiers))

    def test_complete_diagnostic_games(self):
        import json
        from .review_adapter import HERE
        names = json.loads((HERE / 'review_fixture.json').read_text())['names']
        for bracket, seed in [('B3', 710), ('B4', 717)]:
            with self.subTest(bracket=bracket):
                r = diagnostic_game(bracket, seed, names)
                counts = Counter(e['event'] for e in r['events'])
                self.assertIn(r['outcome'], ('win', 'loss', 'draw'))
                for event in ('cast', 'mana', 'attack', 'blocks', 'damage', 'win'):
                    self.assertGreater(counts[event], 0, event)


if __name__ == '__main__':
    unittest.main()
