"""State-based tests of the full-list pilot's specific interactions."""
import unittest
from .full_tests import table, mana, land, permanent
from .integration_cards import AJANI, SEPH, ROOM, ELSPETH


class InteractionTests(unittest.TestCase):
    def test_mobilize_once_and_end_step_drains(self):
        t = table()
        z = permanent(t, 'Zurgo Stormrender')
        attacks = [(z, 1)]
        t.after_attackers(0, attacks)
        self.assertEqual(len(attacks), 2)
        warrior = attacks[1][0]
        self.assertIn(warrior.uid, t.attacking)
        t.attacking.clear()  # end of combat
        life = [p.life for p in t.players]
        t.remove(warrior, 'sacrifice', 'end_step', 0)
        self.assertEqual([p.life for p in t.players][1:], [v-1 for v in life[1:]])

    def test_attack_multipliers_and_firebender(self):
        t = table()
        z = permanent(t, 'Zurgo Stormrender')
        permanent(t, 'Isshin, Two Heavens as One')
        permanent(t, 'Windcrag Siege')
        asc = permanent(t, 'Firebender Ascension')
        attacks = [(z, 1)]
        t.after_attackers(0, attacks)
        self.assertEqual(len(attacks), 4)  # three triggers, no copy yet
        self.assertEqual(asc.quest, 3) if hasattr(asc, 'quest') else self.fail('no quest counters')
        t.attacking.clear()
        attacks = [(z, 1)]
        t.after_attackers(0, attacks)
        self.assertEqual(len(attacks), 7)  # three triggers and three copies

    def test_endless_foot_assault_triggers_for_each_opponent(self):
        t = table()
        permanent(t, 'Endless Foot Assault')
        z = permanent(t, 'Zurgo Stormrender')
        attacks = [(z, 1)]
        t.after_attackers(0, attacks)
        ninjas = [x for x, _ in attacks if 'Ninja' in getattr(x, 'subtypes', ())]
        self.assertEqual(len(ninjas), 3)

    def test_ajani_multiple_cats_one_transform_trigger(self):
        t = table()
        a = permanent(t, AJANI)
        cats = [x for x in t.units(0) if x.token]
        cats += t.token('Cat', 1, 1, types=('Cat',))
        t.remove_many([(x, 'destroy', 'wipe', 1) for x in cats])
        self.assertIsNone(t.owner(a))
        self.assertEqual(sum(e['event'] == 'trigger_queued' and
                             e['ability'] == 'Ajani transforms' for e in t.log), 1)

    def test_ajani_trigger_cannot_return_token_or_departed_source(self):
        t = table()
        token = t.token('Cat', 1, 1, types=('Cat',))[0]
        t.copy_names[token.uid] = AJANI
        t.ajani_transform(token)
        self.assertEqual(t.owner(token), 0)
        a = permanent(t, AJANI)
        t.remove(a, 'exile', 'test', 1)
        t.ajani_transform(a)
        self.assertIsNone(t.owner(a))

    def test_mondrak_doubles_tokens_and_protects(self):
        t = table()
        m = permanent(t, 'Mondrak, Glory Dominus')
        tokens = t.token('Soldier', 1, 1)
        self.assertEqual(len(tokens), 2)
        mana(t, 2)
        self.assertTrue(t.protect_mondrak([m], 'destroy'))
        self.assertFalse(t.remove(m, 'destroy', 'wipe', 1))
        self.assertTrue(all(t.owner(x) is None for x in tokens))

    def test_altar_payment_consumes_real_creature(self):
        t = table()
        altar = permanent(t, "Ashnod's Altar")
        token = t.token('Soldier', 1, 1)[0]
        t.hand = ['Skullclamp#1']
        self.assertTrue(t.cast_action(t.hand[0]))
        self.assertIsNone(t.owner(token))
        self.assertIsNotNone(t.owner(altar))

    def test_arena_exert_and_next_untap(self):
        t = table()
        land(t, 'Mountain')
        land(t, 'Arena of Glory')
        land(t, 'Plains')
        land(t, 'Swamp')
        t.hand = ['Zurgo Stormrender#1']
        self.assertTrue(t.cast_action(t.hand[0]))
        arena = t.permanents_named('Arena of Glory')[0]
        z = next(x for x in t.units(0) if x.commander)
        self.assertIn('haste', z.traits)
        self.assertTrue(arena.exerted)
        t.untap_own()
        self.assertTrue(arena.tapped)
        t.untap_own()
        self.assertFalse(arena.tapped)

    def test_malfunction_redirect_does_not_destroy_original(self):
        t = table()
        z = permanent(t, 'Zurgo Stormrender')
        enemy = t.add(1, 'unit', 5, 5)
        t.hand = ['Deflecting Swat#1']
        self.assertFalse(t.targeted(1, z, 'exile'))
        self.assertIsNotNone(t.owner(z))
        self.assertIsNone(t.owner(enemy))

    def test_squad_and_gallery(self):
        t = table()
        mana(t, 5)
        t.hand = ['Endless Foot Assault#1', ROOM + '#1']
        self.assertTrue(t.cast_action(t.hand[0], squad=2))
        self.assertEqual(len(t.permanents_named('Endless Foot Assault')), 3)
        self.assertTrue(t.cast_action(ROOM + '#1', face=1))
        t.token('Soldier', 1, 1)
        t.token('Soldier', 1, 1)
        self.assertTrue(all(x.power == len(t.units(0)) for x in t.units(0)))

    def test_sephiroth_four_deaths_transform(self):
        t = table()
        s = permanent(t, SEPH)
        for _ in range(4):
            token = t.token('Soldier', 1, 1)[0]
            t.remove(token, 'sacrifice', 'test', 0)
        self.assertEqual(s.face, 1)
        self.assertEqual(t.emblems, 1)
        life = t.players[1].life
        t.remove(t.token('Soldier', 1, 1)[0], 'sacrifice', 'test', 0)
        self.assertEqual(t.players[1].life, life - 1)

    def test_boros_and_clever_protection_differ(self):
        t = table()
        mana(t)
        z = permanent(t, 'Zurgo Stormrender')
        t.hand = ['Clever Concealment#1']
        self.assertTrue(t.cast_action(t.hand[0], targets=(z,)))
        self.assertTrue(z.phased)
        self.assertFalse(t.legal(z, 'exile', 1))
        t.untap_own()
        self.assertFalse(z.phased)
        t.hand = ['Boros Charm#1']
        self.assertTrue(t.cast_action(t.hand[0], mode='indestructible'))
        self.assertFalse(t.remove(z, 'destroy', 'wipe', 1))
        self.assertTrue(t.remove(z, 'exile', 'test', 1))

    def test_eiganjo_and_sokenzan_channel(self):
        t = table()
        mana(t)
        enemy = t.add(1, 'unit', 4, 4)
        t.hand = ['Eiganjo, Seat of the Empire#1', 'Sokenzan, Crucible of Defiance#1']
        self.assertFalse(t.channel_eiganjo(enemy))
        self.assertTrue(t.channel_eiganjo(enemy, combat=True))
        self.assertIsNone(t.owner(enemy))
        t.land_hand_actions()
        self.assertEqual(sum('Spirit' in getattr(x, 'subtypes', ()) for x in t.units(0)), 2)


    def test_attack_card_families(self):
        cases = [
            ('Adeline, Resplendent Cathar', 'Human', 3),
            ('Ainok Strike Leader', 'Goblin', 3),
            ('Anim Pakal, Thousandth Moon', 'Gnome', 1),
            ('General Kreat, the Boltbringer', 'Goblin', 1),
            ('Hero of Bladehold', 'Soldier', 2),
            ('Voice of Victory', 'Warrior', 2),
            ('Stadium Headliner', 'Warrior', 1),
        ]
        for name, subtype, expected in cases:
            with self.subTest(card=name):
                t = table()
                source = permanent(t, name)
                z = permanent(t, 'Zurgo Stormrender')
                attacks = [(source, 1), (z, 1)]
                t.after_attackers(0, attacks)
                self.assertEqual(sum(x.token and subtype in getattr(x, 'subtypes', ()) for x, _ in attacks),
                                 expected + (subtype == 'Warrior'))

    def test_copies_and_additional_combat(self):
        for name in ('Hammers of Moradin', 'Mardu Siegebreaker', 'Redoubled Stormsinger'):
            with self.subTest(card=name):
                t = table()
                z = permanent(t, 'Zurgo Stormrender')
                s = permanent(t, name)
                if name == 'Redoubled Stormsinger':
                    t.token('Soldier', 1, 1)
                attacks = [(s, 1)]
                t.after_attackers(0, attacks)
                self.assertGreater(len(attacks), 1)
        t = table()
        a = permanent(t, 'Aurelia, the Warleader')
        t.after_attackers(0, [(a, 1)])
        t.after_attackers(0, [(a, 1)])
        self.assertEqual(t.extra_combats, 1)

    def test_caesar_sacrifice_requires_another_creature(self):
        t = table()
        c = permanent(t, "Caesar, Legion's Emperor")
        attacks = [(c, 1)]
        t.after_attackers(0, attacks)
        self.assertEqual(len(attacks), 1)
        t.token('Soldier', 1, 1)
        before = len(t.hand)
        t.after_attackers(0, attacks)
        self.assertEqual(len(attacks), 3)
        self.assertEqual(len(t.hand), before + 1)

    def test_jeskai_upkeep_and_mardu_default(self):
        t = table()
        mana(t, 2)
        t.hand = ['Windcrag Siege#1']
        self.assertTrue(t.cast_action(t.hand[0], mode='Jeskai'))
        t.own_turn()
        self.assertTrue(any('Goblin' in getattr(x, 'subtypes', ()) for x in t.units(0)))

    def test_counter_and_cast_stack_are_balanced(self):
        t = table()
        mana(t)
        t.hand = ['Skullclamp#1']
        t.counter_development = lambda i, kind: True
        self.assertFalse(t.cast_action(t.hand[0]))
        self.assertFalse(t.spell_stack)
        self.assertFalse(t.permanents_named('Skullclamp'))
        self.assertEqual([e['event'] for e in t.log if e['event'].startswith('stack_')],
                         ['stack_push', 'stack_pop'])

    def test_dire_tactics_and_despark_targets(self):
        t = table()
        small = t.add(1, 'unit', 2, 2)
        small.mana_value = 2
        big = t.add(2, 'engine')
        big.mana_value = 5
        self.assertNotIn(small, t.spell_candidates('Despark'))
        self.assertIn(big, t.spell_candidates('Despark'))
        self.assertNotIn(big, t.spell_candidates('Dire Tactics'))
        mana(t)
        t.hand = ['Dire Tactics#1']
        life = t.players[0].life
        toughness = small.tough
        self.assertTrue(t.cast_action(t.hand[0], target=small))
        self.assertEqual(t.players[0].life, life - toughness)

    def test_yawgmoth_and_proliferate(self):
        t = table()
        mana(t)
        y = permanent(t, 'Yawgmoth, Thran Physician')
        z = permanent(t, 'Zurgo Stormrender')
        z.plus_counters = 1
        victim = t.token('Soldier', 1, 1)[0]
        enemy = t.add(1, 'unit', 3, 3)
        t.hand = ['Aurelia, the Warleader#1']
        t.activate_proliferate()
        self.assertEqual(z.plus_counters, 2)
        t.activate_extra()
        self.assertIsNone(t.owner(victim))
        self.assertEqual(enemy.tough, 2)
        self.assertIsNotNone(t.owner(y))

    def test_both_profiles_use_real_removal_costs(self):
        for bracket in ('B3', 'B4'):
            with self.subTest(bracket=bracket):
                t = table(bracket)
                mana(t)
                enemy = t.add(1, 'unit', 5, 5)
                t.hand = ['Swords to Plowshares#1']
                self.assertTrue(t.respond_remove(0, enemy, 'combat'))
                self.assertIsNone(t.owner(enemy))
                self.assertTrue(any(e['event'] == 'mana' and e.get('reason') ==
                                    'cast:Swords to Plowshares' for e in t.log))
                self.assertFalse(t.respond_remove(0, enemy, 'combat'))

    def test_sacrifice_response_and_ainok_protection(self):
        t = table()
        permanent(t, 'Goblin Bombardment')
        z = permanent(t, 'Zurgo Stormrender')
        token = t.token('Soldier', 1, 1, attacking=1)[0]
        life = len(t.hand)
        self.assertFalse(t.targeted(1, token, 'exile'))
        self.assertIsNone(t.owner(token))
        self.assertEqual(len(t.hand), life + 1)
        t = table()
        leader = permanent(t, 'Ainok Strike Leader')
        token = t.token('Soldier', 1, 1)[0]
        others = [t.token('Soldier', 1, 1)[0] for _ in range(4)]
        t.try_protection([token] + others, 'destroy')
        self.assertIsNone(t.owner(leader))
        self.assertFalse(t.remove(token, 'destroy', 'test', 1))

    def test_esper_and_charismatic_events(self):
        t = table()
        permanent(t, 'Esper Sentinel')
        before = len(t.hand)
        t.opponent_noncreature(1)
        t.opponent_noncreature(1)
        self.assertEqual(len(t.hand), before + 1)
        permanent(t, 'Charismatic Conqueror')
        before = len(t.units(0))
        creature = t.add(1, 'unit', 3, 3)
        self.assertTrue(creature.tapped)
        t.add(1, 'mana_rock')
        self.assertEqual(len(t.units(0)), before + 1)

    def test_mana_sources_and_fetch(self):
        t = table()
        land(t, 'Mountain')
        land(t, 'Plains')
        t.library = ['Blood Crypt#1']
        self.assertTrue(t.land_play('Arid Mesa#1'))
        self.assertEqual(t.library, [])
        self.assertTrue(t.permanents_named('Blood Crypt'))
        self.assertIsNotNone(t.mana_plan('{R}{W}{B}'))
        self.assertIsNone(t.mana_plan('{B}{B}{B}'))

    def test_teferi_and_life_lock_expire(self):
        t = table()
        mana(t)
        z = permanent(t, 'Zurgo Stormrender')
        t.hand = ["Teferi's Protection#1"]
        self.assertTrue(t.cast_action(t.hand[0]))
        life = t.players[0].life
        t.change_life(0, -10)
        self.assertEqual(t.players[0].life, life)
        self.assertTrue(z.phased)
        t.untap_own()
        self.assertFalse(z.phased)
        self.assertFalse(t.life_locked())

    def test_static_keywords_and_equipment(self):
        t = table()
        z = permanent(t, 'Zurgo Stormrender')
        permanent(t, 'Rising of the Day')
        self.assertIn('haste', z.traits)
        self.assertEqual(z.power, z.base_power + 1)
        greaves = permanent(t, 'Lightning Greaves')
        t.equip_greaves()
        self.assertEqual(greaves.attached_to, z.uid)
        self.assertFalse(t.legal(z, 'exile', 1))
        permanent(t, 'Dolmen Gate')
        t.attacking[z.uid] = 1
        blocker = t.add(1, 'unit', 5, 5)
        self.assertEqual(t.combat_damage_amount(blocker, z, 5), 0)
        t.attacking.clear()
        self.assertEqual(t.combat_damage_amount(blocker, z, 5), 5)

    def test_token_entry_death_engines(self):
        t = table()
        permanent(t, 'Belladonna Took')
        permanent(t, 'Elas il-Kor, Sadistic Pilgrim')
        permanent(t, 'Warleader\'s Call')
        permanent(t, 'Pitiless Plunderer')
        permanent(t, 'Mayhem Devil')
        before = t.players[0].life
        tokens = [t.token('Soldier', 1, 1)[0] for _ in range(3)]
        self.assertEqual(t.players[0].life, before + 4)
        self.assertTrue(all(x.power == 3 for x in tokens))
        before = t.players[1].life
        t.remove(tokens[0], 'sacrifice', 'test', 0)
        self.assertTrue(any(t.name(x) == '@Treasure' for x in t.players[0].board))
        self.assertTrue(any(p.life < before for p in t.players[1:]))
        self.assertTrue(any(e['event'] == 'trigger_resolved' and
                            e['ability'] == 'Mayhem Devil' for e in t.log))

    def test_ocelot_city_blessing_copies_tokens(self):
        t = table()
        permanent(t, 'Ocelot Pride')
        mana(t)
        t.gain_life(1)
        before = len(t.units(0))
        t.ocelot_end()
        self.assertTrue(t.city_blessing)
        self.assertEqual(len(t.units(0)), before + 2)

    def test_elspeth_and_ajani_loyalty(self):
        t = table()
        e = permanent(t, ELSPETH)
        tokens = t.token('Soldier', 1, 1)
        self.assertEqual(len(tokens), 2)
        t.activate_walkers()
        self.assertEqual(e.loyalty, 6)
        t.walker_used.clear()
        t.activate_walkers()
        self.assertTrue(all('flying' in x.traits for x in t.units(0)))
        t = table()
        permanent(t, AJANI)
        t.remove(next(x for x in t.units(0) if x.token), 'destroy', 'test', 1)
        a = next(x for x in t.players[0].board if t.name(x) == AJANI)
        t.token('Cat', 1, 1, types=('Cat',))
        t.activate_walkers()
        self.assertEqual(a.loyalty, 5)

    def test_mana_artifacts_and_life_cost(self):
        t = table()
        for name in ('Sol Ring', 'Arcane Signet', 'Talisman of Conviction',
                     'Talisman of Hierarchy'):
            permanent(t, name)
        self.assertTrue(t.pay_mana('{R}{W}{B}{2}'))
        self.assertFalse(t.pay_mana('{R}{R}{R}'))
        self.assertGreaterEqual(t.players[0].life, 38)

    def test_grim_hireling_treasures_and_removal(self):
        t = table()
        g = permanent(t, 'Grim Hireling')
        t.damage_sources = [(g, 'Grim Hireling', 1)]
        t.after_damage_step(0, [(g, 1, 2)], 1, None)
        self.assertEqual(sum(t.name(x) == '@Treasure' for x in t.players[0].board), 2)
        enemy = t.add(2, 'unit', 2, 2)
        land(t, 'Swamp')
        t.activate_extra()
        self.assertIsNone(t.owner(enemy))

    def test_response_modes_and_convoke(self):
        t = table()
        z = permanent(t, 'Zurgo Stormrender')
        t.hand = ['Flawless Maneuver#1']
        self.assertTrue(t.cast_action(t.hand[0]))
        self.assertFalse(t.remove(z, 'destroy', 'test', 1))
        t = table()
        z = permanent(t, 'Zurgo Stormrender')
        t.token('Soldier', 1, 1, ('white',))
        t.token('Soldier', 1, 1)
        t.token('Soldier', 1, 1)
        t.hand = ['Clever Concealment#1']
        self.assertTrue(t.cast_action(t.hand[0], targets=(z,)))
        self.assertTrue(z.phased)
        self.assertTrue(any(e['event'] == 'convoke' for e in t.log))
        t = table()
        mana(t)
        enemy = t.add(1, 'mana_rock')
        t.hand = ['Untimely Malfunction#1']
        self.assertTrue(t.cast_action(t.hand[0], mode='destroy', target=enemy))
        self.assertIsNone(t.owner(enemy))

    def test_tutorless_land_conditions_and_modal_faces(self):
        t = table()
        land(t, 'Mountain')
        self.assertTrue(t.land_play('Fell the Profane // Fell Mire#1'))
        self.assertIn('B', t.land_mana(t.lands()[-1]))
        self.assertTrue(t.land_play('Malakir Rebirth // Malakir Mire#1'))
        self.assertTrue(t.lands()[-1].tapped)
        self.assertTrue(t.land_play('Reflecting Pool#1'))
        self.assertIn('R', t.land_mana(t.lands()[-1]))

    def test_full_turn_uses_submitted_cards_in_both_profiles(self):
        for bracket in ('B3', 'B4'):
            with self.subTest(bracket=bracket):
                t = table(bracket)
                mana(t, 4)
                t.hand = ['Warleader\'s Call#1', 'Rising of the Day#1']
                t.policy_attackers = lambda i, candidates, foes, blocks: (
                    (list(candidates), foes[0]) if i == 0 and foes else ([], None))
                t.own_turn()
                events = t.log
                self.assertTrue(any(e['event'] == 'cast' and
                                    e['card'] == 'Warleader\'s Call#1' for e in events))
                self.assertTrue(any(e['event'] == 'cast' and
                                    e['card'] == 'Zurgo Stormrender#1' for e in events))
                self.assertTrue(any(e['event'] == 'attack' and e['player'] == 0 for e in events))
                self.assertFalse(t.spell_stack)
                self.assertFalse(t.attacking)

    def test_exotic_orchard_uses_explicit_profile_assumptions(self):
        t = table()
        for p in t.players[1:]:
            p.lands = 0
        t.players[1].archetype = 'control_combo'
        t.players[1].lands = 2
        land(t, 'Exotic Orchard')
        orchard = t.permanents_named('Exotic Orchard')[0]
        self.assertEqual(set(t.land_mana(orchard)), {'U', 'B'})
        t.players[1].alive = False
        self.assertEqual(set(t.land_mana(orchard)), set())

    def test_commander_tax_in_full_path(self):
        t = table()
        mana(t)
        self.assertTrue(t.cast_action(t.cmd))
        z = next(x for x in t.units(0) if x.commander)
        t.remove(z, 'exile', 'test', 1)
        self.assertTrue(t.cast_action(t.cmd))
        casts = [e for e in t.log if e['event'] == 'cast' and e['card'] == t.cmd]
        self.assertEqual([e['tax'] for e in casts], [0, 2])

    def test_myrel_voice_and_delney_restrictions(self):
        t = table()
        myrel = permanent(t, 'Myrel, Shield of Argive')
        before = len(t.units(0))
        t.after_attackers(0, [(myrel, 1)])
        self.assertGreater(len(t.units(0)), before)
        self.assertFalse(t.answer(1, 'remove', 'combat'))
        t = table()
        permanent(t, 'Delney, Streetwise Lookout')
        z = permanent(t, 'Zurgo Stormrender')
        z.power = 2
        self.assertEqual(t.trigger_count(z), 2)
        blocker = t.add(1, 'unit', 4, 4)
        self.assertFalse(t.can_block(z, blocker))

    def test_martyr_prevents_next_damage_event(self):
        t = table()
        source = t.add(1, 'unit', 5, 5)
        t.prevention.append(source.uid)
        self.assertEqual(t.combat_damage_amount(source, t.players[0], 5), 0)
        self.assertEqual(t.combat_damage_amount(source, t.players[0], 2), 0)
        t.before_damage_step(1, 1)
        self.assertEqual(t.combat_damage_amount(source, t.players[0], 5), 5)

    def test_face_breaker_and_scry_outlet(self):
        t = table()
        permanent(t, 'Professional Face-Breaker')
        t.treasure()
        t.hand = []
        self.assertTrue(t.activate_facebreaker())
        self.assertTrue(t.exiled_playable)
        self.assertFalse(any(t.name(x) == '@Treasure' for x in t.players[0].board))
        seer = permanent(t, 'Viscera Seer')
        token = t.token('Soldier', 1, 1)[0]
        self.assertTrue(t.sacrifice(seer, token))
        self.assertIsNone(t.owner(token))

    def test_purphoros_devotion_and_pump(self):
        t = table()
        p = permanent(t, 'Purphoros, God of the Forge')
        self.assertNotEqual(p.kind, 'unit')
        permanent(t, 'Warleader\'s Call')
        permanent(t, 'Zurgo Stormrender')
        permanent(t, 'Rising of the Day')
        permanent(t, 'Mayhem Devil')
        t.refresh_board()
        self.assertEqual(p.kind, 'unit')
        mana(t)
        z = next(x for x in t.units(0) if x.commander)
        t.attacking[z.uid] = 1
        for opponent in t.players[1:]:
            opponent.life = 1
        before = z.power
        t.activate_pumps()
        self.assertEqual(z.power, before + 1)

    def test_each_submitted_land_in_full_table(self):
        from .review_adapter import submitted
        data, zones = submitted()
        names = {n for n in zones['Maindeck'] if 'Land' in data[n]['type_line'].split(' // ')[0]}
        for name in sorted(names):
            with self.subTest(card=name):
                t = table()
                t.players[1].lands = 1
                t.library = ['Blood Crypt#1', 'Godless Shrine#1', 'Sacred Foundry#1']
                for basic in ('Mountain', 'Plains', 'Swamp'):
                    land(t, basic)
                self.assertTrue(t.land_play(name + '#1'))
                played = t.lands()[-1]
                self.assertTrue(t.land_mana(played))
                if name in ('Arid Mesa', 'Bloodstained Mire', 'Marsh Flats'):
                    self.assertTrue(any(e['event'] == 'fetch' for e in t.log))

    def test_outlet_variants_pay_their_costs(self):
        for name, mana_result in (("Ashnod's Altar", 'CC'), ('Phyrexian Altar', 'R'),
                                   ('Warren Soultrader', ''), ('Goblin Bombardment', ''),
                                   ('Viscera Seer', '')):
            with self.subTest(outlet=name):
                t = table()
                outlet = permanent(t, name)
                token = t.token('Soldier', 1, 1)[0]
                life = t.players[0].life
                self.assertTrue(t.sacrifice(outlet, token, color='R'))
                self.assertIsNone(t.owner(token))
                self.assertEqual(''.join(t.floating), mana_result)
                if name == 'Warren Soultrader':
                    self.assertEqual(t.players[0].life, life - 1)
                    self.assertTrue(any(t.name(x) == '@Treasure' for x in t.players[0].board))

    def test_arabella_attack_and_recon_window(self):
        t = table()
        a = permanent(t, 'Arabella, Abandoned Doll')
        t.token('Soldier', 1, 1)
        before = [p.life for p in t.players]
        t.after_attackers(0, [(a, 1)])
        self.assertGreater(t.players[0].life, before[0])
        self.assertTrue(all(p.life < before[p.seat] for p in t.players[1:]))
        permanent(t, 'Reconnaissance')
        a.tapped = True
        t.attacking[a.uid] = 1
        t.end_combat()
        self.assertFalse(a.tapped)
        self.assertNotIn(a.uid, t.attacking)

    def test_martyr_uses_sacrifice_at_block_window(self):
        t = table()
        permanent(t, "Martyr's Cause")
        token = t.token('Soldier', 1, 1)[0]
        source = t.add(1, 'unit', 5, 5)
        t.after_blocks(1, [(source, 0)], {})
        self.assertIsNone(t.owner(token))
        self.assertEqual(t.combat_damage_amount(source, t.players[0], 5), 0)

    def test_spell_modes_and_cost_restrictions(self):
        t = table()
        mana(t)
        z = permanent(t, 'Zurgo Stormrender')
        t.hand = ['Boros Charm#1', 'Grand Crescendo#1']
        self.assertTrue(t.cast_action(t.hand[0], mode='double', target=z))
        self.assertIn('double', z.traits)
        self.assertTrue(t.cast_action('Grand Crescendo#1', x=2))
        self.assertFalse(t.remove(z, 'destroy', 'test', 1))
        self.assertTrue(t.remove(z, 'exile', 'test', 1))
        t = table()
        t.hand = ['Deflecting Swat#1']
        self.assertFalse(t.cast_action(t.hand[0], mode='redirect'))

    def test_profiled_protection_leaves_wipe_legal(self):
        for bracket in ('B3', 'B4'):
            with self.subTest(bracket=bracket):
                t = table(bracket)
                z = permanent(t, 'Zurgo Stormrender')
                other = t.add(1, 'unit', 4, 4)
                t.hand = ['Flawless Maneuver#1']
                t.wipe(1, force=True)
                self.assertIsNotNone(t.owner(z))
                self.assertIsNone(t.owner(other))
                self.assertFalse(t.spell_stack)

    def test_tactical_finish_and_temporary_weakening(self):
        t = table()
        mana(t)
        t.players[1].life = 4
        t.hand = ['Boros Charm#1']
        t.tactical_finish()
        self.assertFalse(t.players[1].alive if t.winner is not None else t.players[1].life > 0)
        t = table()
        target = t.add(1, 'unit', 5, 5)
        power, tough = target.power, target.tough
        t.weaken(target, 1)
        self.assertEqual((target.power, target.tough), (power-1, tough-1))
        t.finish()
        self.assertEqual((target.power, target.tough), (power, tough))

    def test_walker_loyalty_cost_and_state_action(self):
        t = table()
        e = permanent(t, ELSPETH)
        enemy = t.add(1, 'unit', 10, 10)
        enemy.mana_value = 4
        e.loyalty = 3
        t.activate_walkers()
        self.assertIsNone(t.owner(enemy))
        self.assertIsNone(t.owner(e))

    def test_utility_lands_require_their_conditions(self):
        t = table()
        permanent(t, 'Zurgo Stormrender')
        land(t, 'Minas Tirith')
        land(t, "Shizo, Death's Storehouse")
        land(t, 'Plains')
        land(t, 'Swamp')
        land(t, 'Swamp')
        t.attacked_count = 2
        t.hand = []
        t.activate_utility()
        z = next(x for x in t.units(0) if x.commander)
        self.assertIn('fear', z.traits)
        self.assertEqual(len(t.hand), 1)
        t = table()
        land(t, 'Minas Tirith')
        self.assertTrue(t.lands()[0].tapped)

    def test_register_references_real_tests_and_all_cards(self):
        import importlib
        from .build_full_register import GROUPS, LIMITS
        from .review_adapter import submitted
        data, zones = submitted()
        mapping = {n: (group, tests) for group, tests, names in GROUPS for n in names}
        for n in set(zones['Commander'] + zones['Maindeck']):
            if 'Land' in data[n]['type_line'].split(' // ')[0] and n not in mapping:
                continue
            self.assertIn(n, mapping)
            group, tests = mapping[n]
            self.assertIn(group, LIMITS)
            for test in tests.split(';'):
                self.assertTrue(any(hasattr(cls, test) for cls in (
                    InteractionTests, importlib.import_module('projects.zurgo.full_tests').FullIntegrationTests)),
                    (n, test))
