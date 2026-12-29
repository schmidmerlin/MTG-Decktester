"""Deterministic explicit-opponent fixtures on the Zurgo pilot."""
import unittest
from projects.zurgo.sideboard_path_tests import table, permanent, mana, cast


def counter_pool(t, seat):
    from profile_answers import COUNTERS
    for p in t.players[1:]:
        p.response_pool = []
        t.refresh_answers(p.seat)
    p = t.players[seat]
    p.response_pool = [dict(kind='counter', spell=COUNTERS[0], pos=1, used=False)]
    p.mana = 5
    t.refresh_answers(seat)


class OpponentPathTests(unittest.TestCase):
    def test_abstract_counters_are_blue_in_both_brackets(self):
        for bracket in ('B3', 'B4'):
            for blast in ('Pyroblast', 'Red Elemental Blast'):
                with self.subTest(bracket=bracket, blast=blast):
                    t = table(blast, bracket=bracket)
                    mana(t)
                    t.hand.append(blast + '#1')
                    counter_pool(t, 1)
                    self.assertFalse(t.counter_development(0, 'commander'))
                    self.assertNotIn(blast + '#1', t.hand)
                    self.assertEqual(t.players[1].answers['counter'], 0)
                    self.assertTrue(any(c.zone == 'graveyard' and c.colors == {'U'}
                                        for c in t.opponent_cards))

    def test_abstract_counter_without_red_mana_still_resolves(self):
        t = table('Pyroblast')
        t.hand.append('Pyroblast#1')
        counter_pool(t, 1)
        self.assertTrue(t.counter_development(0, 'commander'))
        self.assertIn('Pyroblast#1', t.hand)

    def test_blast_saves_real_commander_cast(self):
        for bracket in ('B3', 'B4'):
            t = table('Pyroblast', bracket=bracket)
            mana(t)
            t.hand.append('Pyroblast#1')
            counter_pool(t, 1)
            self.assertTrue(t.cast_action(t.cmd))
            self.assertTrue(any(u.commander for u in t.units(0)))
            self.assertNotIn('Pyroblast#1', t.hand)

    def test_blast_can_save_a_countered_wipe(self):
        t = table('Red Elemental Blast')
        mana(t)
        t.hand.append('Red Elemental Blast#1')
        counter_pool(t, 1)
        target = t.add(1, 'unit', 10, 10)
        self.assertFalse(t.intercept(0, 'wipe', [target]))
        self.assertNotIn('Red Elemental Blast#1', t.hand)

    def test_noncreature_counter_cannot_counter_commander(self):
        from profile_answers import COUNTERS
        t = table('Pyroblast')
        mana(t)
        t.hand.append('Pyroblast#1')
        counter_pool(t, 1)
        t.players[1].response_pool[0]['spell'] = next(s for s in COUNTERS if s.name == 'Negate')
        self.assertFalse(t.counter_development(0, 'commander'))
        self.assertIn('Pyroblast#1', t.hand)
        self.assertFalse(t.players[1].response_pool[0]['used'])

    def test_abstract_counter_on_opponent_is_not_blasted(self):
        t = table('Pyroblast')
        mana(t)
        t.hand.append('Pyroblast#1')
        counter_pool(t, 2)
        self.assertTrue(t.counter_development(1, 'commander'))
        self.assertIn('Pyroblast#1', t.hand)

    def test_archivist_search_draws_after_search(self):
        t = table('Archivist of Oghma')
        permanent(t, 'Archivist of Oghma')
        c = t.opponent_card('Plains', 1, types=('Land',))
        hand, life = len(t.hand), t.players[0].life
        self.assertIs(t.opponent_search(1, [c]), c)
        self.assertEqual(c.zone, 'hand')
        self.assertEqual((len(t.hand), t.players[0].life), (hand + 1, life + 1))
        t.opponent_search(0, [])
        self.assertEqual(len(t.hand), hand + 1)

    def test_agent_controls_search_and_exiles(self):
        t = table('Opposition Agent')
        permanent(t, 'Opposition Agent')
        a = t.opponent_card('Plains', 2, types=('Land',))
        b = t.opponent_card('Mountain', 2, types=('Land',))
        seen = []
        def choose(controller, choices):
            seen.append(controller)
            return choices[-1]
        self.assertIs(t.opponent_search(2, [a, b], choose), b)
        self.assertEqual(seen, [0])
        self.assertEqual(b.zone, 'exile')
        self.assertEqual(t.opponent_cast_permissions[b], 'persistent')
        self.assertEqual(a.zone, 'library')
        t.expire_opponent_permissions()
        self.assertIn(b, t.opponent_cast_permissions)

    def test_voidwalker_replaces_and_sacrifices(self):
        t = table('Dauthi Voidwalker')
        u = permanent(t, 'Dauthi Voidwalker')
        u.entered = 0
        c = t.opponent_card('Mountain', 1, types=('Land',), zone='hand')
        self.assertEqual(t.opponent_move(c, 'graveyard'), 'exile')
        self.assertTrue(c.void)
        self.assertTrue(t.activate_voidwalker(u, c))
        self.assertIsNone(t.owner(u))
        self.assertEqual(t.opponent_cast_permissions[c], 'free_turn')
        t.expire_opponent_permissions()
        self.assertNotIn(c, t.opponent_cast_permissions)

    def test_voidwalker_does_not_replace_own_graveyard(self):
        t = table('Dauthi Voidwalker')
        permanent(t, 'Dauthi Voidwalker')
        own = permanent(t, 'Zurgo Stormrender')
        key = t.ids[own.uid]
        t.remove(own, 'destroy', 'test', 1)
        self.assertIn(t.zones.locations[key], ('graveyard', 'command'))
        c = t.opponent_card('Plains', 1, types=('Land',), zone='graveyard')
        self.assertEqual(t.opponent_move(c, 'hand'), 'hand')
        self.assertFalse(c.void)

    def test_ragavan_combat_exiles_top_card(self):
        t = table('Ragavan, Nimble Pilferer')
        u = permanent(t, 'Ragavan, Nimble Pilferer')
        c = t.opponent_card('Plains', 1, types=('Land',))
        t.damage_sources = []
        t.after_damage_step(0, [(u, 1, 2)], 'normal', [])
        self.assertEqual(c.zone, 'exile')
        self.assertEqual(t.opponent_cast_permissions[c], 'turn')
        t.expire_opponent_permissions()
        self.assertNotIn(c, t.opponent_cast_permissions)

    def test_blasts_counter_blue_spell(self):
        for name in ('Pyroblast', 'Red Elemental Blast'):
            t = table(name)
            mana(t)
            c = t.opponent_card('Counterspell', 1, colors=('U',), types=('Instant',), zone='hand')
            t.hand.append(name + '#1')
            effects = []
            self.assertFalse(t.cast_opponent_spell(c, lambda: effects.append(True)))
            self.assertEqual(c.zone, 'graveyard')
            self.assertFalse(effects)

    def test_blasts_differ_on_nonblue_target(self):
        for name, legal in (('Pyroblast', True), ('Red Elemental Blast', False)):
            t = table(name)
            mana(t)
            c = t.opponent_card('Dark Ritual', 1, colors=('B',), types=('Instant',), zone='hand')
            t.hand.append(name + '#1')
            effects = []
            self.assertTrue(t.cast_opponent_spell(c, lambda: effects.append(True)))
            self.assertEqual(effects, [True])
            self.assertEqual(name + '#1' not in t.hand, legal)

    def test_agent_exile_cast_uses_any_colour(self):
        t = table('Opposition Agent')
        permanent(t, 'Opposition Agent')
        c = t.opponent_card('Dark Ritual', 1, colors=('B',), types=('Instant',))
        t.opponent_search(1, [c])
        for _ in range(1):
            t.land_play('Mountain#1')
        before = t.players[0].mana
        self.assertTrue(t.play_opponent_exile(c))
        self.assertEqual(c.zone, 'graveyard')
        self.assertNotIn(c, t.opponent_cast_permissions)
        self.assertGreater(t.players[0].mana, before)

    def test_voidwalker_free_cast_and_timing(self):
        t = table('Dauthi Voidwalker')
        u = permanent(t, 'Dauthi Voidwalker')
        u.entered = 0
        c = t.opponent_card('Dark Ritual', 1, colors=('B',), types=('Instant',), zone='hand')
        t.opponent_move(c, 'graveyard')
        self.assertTrue(t.activate_voidwalker(u, c))
        self.assertTrue(t.play_opponent_exile(c))
        self.assertEqual(c.zone, 'graveyard')

    def test_ragavan_dash_haste_and_end_step(self):
        t = table('Ragavan, Nimble Pilferer')
        mana(t)
        self.assertTrue(cast(t, 'Ragavan, Nimble Pilferer', mode='dash'))
        u = t.permanents_named('Ragavan, Nimble Pilferer')[0]
        self.assertTrue(t.ready(u))
        t.finish()
        self.assertFalse(t.permanents_named('Ragavan, Nimble Pilferer'))
        self.assertIn('Ragavan, Nimble Pilferer#1', t.hand)

    def test_ragavan_exile_expires_and_cannot_play_land(self):
        t = table('Ragavan, Nimble Pilferer')
        u = permanent(t, 'Ragavan, Nimble Pilferer')
        c = t.opponent_card('Mountain', 1, types=('Land',))
        t.opponent_hit_exile(u, 1, c)
        self.assertFalse(t.play_opponent_exile(c))
        t.expire_opponent_permissions()
        self.assertFalse(t.play_opponent_exile(c))

    def test_blasts_destroy_only_legal_blue_permanents(self):
        for name in ('Pyroblast', 'Red Elemental Blast'):
            t = table(name)
            mana(t)
            c = t.opponent_card('Blue creature', 1, colors=('U',), types=('Creature',), zone='battlefield')
            u = t.add(1, 'unit', 2, 2, ('blue',))
            t.bind_opponent_permanent(c, u)
            self.assertTrue(cast(t, name, target=c))
            self.assertIsNone(t.owner(u))
            self.assertEqual(c.zone, 'graveyard')

    def test_blast_does_not_destroy_indestructible(self):
        t = table('Pyroblast')
        mana(t)
        c = t.opponent_card('Blue creature', 1, colors=('U',), types=('Creature',), zone='battlefield')
        u = t.add(1, 'unit', 2, 2, ('blue', 'indestructible'))
        t.bind_opponent_permanent(c, u)
        self.assertTrue(cast(t, 'Pyroblast', target=c))
        self.assertEqual(c.zone, 'battlefield')
        self.assertEqual(t.owner(u), 1)

    def test_b4_explicit_opponent_windows(self):
        t = table('Archivist of Oghma', 'Opposition Agent', 'Dauthi Voidwalker',
                  'Ragavan, Nimble Pilferer', 'Pyroblast', 'Red Elemental Blast', bracket='B4')
        for name in ('Archivist of Oghma', 'Opposition Agent', 'Dauthi Voidwalker',
                     'Ragavan, Nimble Pilferer'):
            permanent(t, name)
        c = t.opponent_card('Dark Ritual', 1, colors=('B',), types=('Instant',))
        life = t.players[0].life
        t.opponent_search(1, [c])
        self.assertEqual(c.zone, 'exile')
        self.assertEqual(t.players[0].life, life + 1)
        self.assertTrue(t.play_opponent_exile(c))
        u = t.permanents_named('Dauthi Voidwalker')[0]
        u.entered = 0
        d = t.opponent_card('Dark Ritual', 2, colors=('B',), types=('Instant',), zone='hand')
        t.opponent_move(d, 'graveyard')
        self.assertTrue(t.activate_voidwalker(u, d))
        self.assertTrue(t.play_opponent_exile(d))
        for name in ('Pyroblast', 'Red Elemental Blast'):
            mana(t)
            t.hand.append(name + '#1')
            spell = t.opponent_card('Counterspell', 3, colors=('U',), types=('Instant',), zone='hand')
            self.assertFalse(t.cast_opponent_spell(spell, lambda: self.fail('Countered spell resolved')))

    def test_pilot_plays_agent_card_in_main(self):
        t = table('Opposition Agent')
        permanent(t, 'Opposition Agent')
        c = t.opponent_card('Dark Ritual', 1, colors=('B',), types=('Instant',))
        t.opponent_search(1, [c])
        t.hand.clear()
        mana(t)
        t.play_main(allow_land=False)
        self.assertEqual(c.zone, 'graveyard')

    def test_voidwalker_summoning_sickness_blocks_activation(self):
        t = table('Dauthi Voidwalker')
        u = permanent(t, 'Dauthi Voidwalker')
        u.entered = t.players[0].turns
        c = t.opponent_card('Dark Ritual', 1, zone='hand')
        t.opponent_move(c, 'graveyard')
        self.assertFalse(t.activate_voidwalker(u, c))
        self.assertEqual(t.owner(u), 0)
        self.assertTrue(c.void)

    def test_blast_cannot_target_hexproof_permanent(self):
        t = table('Red Elemental Blast')
        mana(t)
        c = t.opponent_card('Blue creature', 1, colors=('U',), types=('Creature',), zone='battlefield')
        u = t.add(1, 'unit', 2, 2, ('blue', 'hexproof'))
        t.bind_opponent_permanent(c, u)
        self.assertFalse(cast(t, 'Red Elemental Blast', target=c))
        self.assertEqual(t.owner(u), 1)

    def test_pilot_prefers_normal_ragavan_on_open_board(self):
        t = table('Ragavan, Nimble Pilferer')
        mana(t)
        t.hand.append('Ragavan, Nimble Pilferer#1')
        t.play_main(allow_land=False)
        u = t.permanents_named('Ragavan, Nimble Pilferer')[0]
        self.assertFalse(getattr(u, 'dash_return', False))
        self.assertFalse(t.ready(u))
        t.finish()
        self.assertEqual(t.owner(u), 0)

    def test_pilot_dashes_for_unique_combat_damage_trigger(self):
        for payoff in ('Grim Hireling', 'Professional Face-Breaker'):
            with self.subTest(payoff=payoff):
                t = table('Ragavan, Nimble Pilferer', payoff)
                p = permanent(t, payoff)
                p.tapped = True
                mana(t)
                t.hand.append('Ragavan, Nimble Pilferer#1')
                t.play_main(allow_land=False)
                u = t.permanents_named('Ragavan, Nimble Pilferer')[0]
                self.assertTrue(getattr(u, 'dash_return', False))
                self.assertTrue(t.ready(u))
                t.finish()
                self.assertIn('Ragavan, Nimble Pilferer#1', t.hand)

    def test_pilot_prefers_normal_when_another_attacker_connects(self):
        t = table('Ragavan, Nimble Pilferer', 'Grim Hireling')
        permanent(t, 'Grim Hireling')
        t.players[0].turns += 1
        mana(t)
        t.hand.append('Ragavan, Nimble Pilferer#1')
        t.play_main(allow_land=False)
        self.assertFalse(getattr(t.permanents_named('Ragavan, Nimble Pilferer')[0], 'dash_return', False))

    def test_pilot_keeps_mana_for_another_spell(self):
        t = table('Ragavan, Nimble Pilferer', 'Grim Hireling', 'Dark Ritual')
        p = permanent(t, 'Grim Hireling')
        p.tapped = True
        t.land_play('Mountain#1')
        t.land_play('Swamp#1')
        for land in t.lands():
            land.tapped = True
        next(x for x in t.lands() if t.name(x) == 'Mountain').tapped = False
        next(x for x in t.lands() if t.name(x) == 'Swamp').tapped = False
        t.hand.extend(['Ragavan, Nimble Pilferer#1', 'Dark Ritual#1'])
        self.assertEqual(t.ragavan_cast_mode(), 'normal')

    def test_pilot_dashes_for_lethal(self):
        t = table('Ragavan, Nimble Pilferer')
        mana(t)
        t.players[1].life = 2
        t.hand.append('Ragavan, Nimble Pilferer#1')
        t.play_main(allow_land=False)
        self.assertTrue(getattr(t.permanents_named('Ragavan, Nimble Pilferer')[0], 'dash_return', False))

    def test_pilot_keeps_ragavan_when_all_defenders_block(self):
        t = table('Ragavan, Nimble Pilferer')
        mana(t)
        for seat in (1, 2, 3):
            t.add(seat, 'unit', 2, 2)
        t.hand.append('Ragavan, Nimble Pilferer#1')
        t.play_main(allow_land=False)
        u = t.permanents_named('Ragavan, Nimble Pilferer')[0]
        self.assertFalse(getattr(u, 'dash_return', False))
        self.assertFalse(t.ready(u))

    def test_voidwalker_shadow_combat_restrictions(self):
        t = table('Dauthi Voidwalker')
        u = permanent(t, 'Dauthi Voidwalker')
        ordinary = t.add(1, 'unit', 2, 2)
        shadow = t.add(1, 'unit', 2, 2, ('shadow',))
        self.assertIn('shadow', u.traits)
        self.assertFalse(t.can_block(u, ordinary))
        self.assertFalse(t.can_block(ordinary, u))
        self.assertTrue(t.can_block(u, shadow))

    def test_archivist_pilot_holds_flash_until_end_step(self):
        t = table('Archivist of Oghma')
        mana(t)
        t.hand.append('Archivist of Oghma#1')
        t.play_main(allow_land=False)
        self.assertIn('Archivist of Oghma#1', t.hand)
        t.finish()
        self.assertTrue(t.permanents_named('Archivist of Oghma'))

    def test_archivist_pilot_cannot_flash_without_mana(self):
        t = table('Archivist of Oghma')
        t.hand.append('Archivist of Oghma#1')
        t.finish()
        self.assertIn('Archivist of Oghma#1', t.hand)

    def test_ragavan_dash_reserves_dawns_truce(self):
        t = table('Ragavan, Nimble Pilferer', 'Grim Hireling', "Dawn's Truce")
        p = permanent(t, 'Grim Hireling')
        p.tapped = True
        for land in t.lands():
            land.tapped = True
        for name in ('Mountain', 'Plains', 'Swamp'):
            next(x for x in t.lands() if t.name(x) == name).tapped = False
        t.hand.extend(['Ragavan, Nimble Pilferer#1', "Dawn's Truce#1"])
        self.assertTrue(t.preserves_response('{R}'))
        self.assertFalse(t.preserves_response('{1}{R}'))
        self.assertEqual(t.ragavan_cast_mode(), 'normal')

    def test_ragavan_dash_empty_hand_late_for_access(self):
        t = table('Ragavan, Nimble Pilferer')
        mana(t)
        t.players[0].turns = 5
        t.hand.append('Ragavan, Nimble Pilferer#1')
        t.play_main(allow_land=False)
        self.assertTrue(getattr(t.permanents_named('Ragavan, Nimble Pilferer')[0], 'dash_return', False))

    def test_ragavan_normal_when_damage_prevented(self):
        t = table('Ragavan, Nimble Pilferer', 'Grim Hireling')
        p = permanent(t, 'Grim Hireling')
        p.tapped = True
        mana(t)
        t.damage_prevented = lambda seat: seat != 0
        t.hand.append('Ragavan, Nimble Pilferer#1')
        self.assertEqual(t.ragavan_cast_mode(), 'normal')

    def test_ragavan_competing_x_spell_does_not_break_planning(self):
        t = table('Ragavan, Nimble Pilferer', 'Grim Hireling', 'Grand Crescendo')
        p = permanent(t, 'Grim Hireling')
        p.tapped = True
        mana(t)
        t.hand.extend(['Ragavan, Nimble Pilferer#1', 'Grand Crescendo#1'])
        self.assertIn(t.ragavan_cast_mode(), ('normal', 'dash'))

