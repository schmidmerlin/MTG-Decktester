"""Focused deterministic tests on the actual Zurgo sideboard pilot."""
import unittest

from projects.zurgo.sideboard_rules import SideboardB3, SideboardB4
from projects.zurgo.sideboard_preflight import load_pool
from projects.zurgo.review_adapter import submitted
from projects.zurgo.playable_adapter import b3, b4


def table(*cards, bracket='B3'):
    data, zones = submitted()
    _, _, _, extra = load_pool()
    data.update(extra)
    # A bounded deterministic fixture, keeping the same 100-card path.
    main = list(zones['Maindeck'])
    for i, name in enumerate(cards):
        main[i] = name
    cfg = b3.calibrated() if bracket == 'B3' else b4.High.default_config()
    cls = SideboardB3 if bracket == 'B3' else SideboardB4
    t = cls(['pilot', 'aggro', 'stompy', 'control_combo'] if bracket == 'B3'
            else ['pilot', 'board', 'control', 'board'], 710, cfg)
    if bracket == 'B4':
        t.setup()
    t.prepare_sideboard(data, zones['Commander'] + main)
    t.hand = []
    t.active = 0
    t.phase = "main"
    t.players[0].turns = 4
    for p in t.players[1:]:
        p.answers.clear()
    return t


def mana(t):
    for n in ('Mountain', 'Plains', 'Swamp') * 4:
        t.land_play(n + '#1')


def permanent(t, name):
    key = name + '#1'
    if t.mana_plan(t.card_cost(name)) is None:
        mana(t)
    t.hand.append(key)
    if not t.cast_action(key):
        raise AssertionError('Cast failed: ' + name)
    return next(x for x in t.pieces(0) if t.ids.get(x.uid) == key)


def cast(t, name, **kw):
    t.hand.append(name + '#1')
    return t.cast_action(name + '#1', **kw)


class SideboardPathTests(unittest.TestCase):
    def test_target_scoring_ignores_eliminated_players(self):
        t = table()
        dead = t.add(3, 'unit', 3, 3)
        t.players[3].alive = False
        self.assertEqual(t.target_score(0, dead, {1: 2, 2: 3}), float('-inf'))

    def test_variable_cost_feasibility_uses_zero_x(self):
        t = table()
        mana(t)
        self.assertEqual(t.mana_plan('{X}{W}{W}'), t.mana_plan('{0}{W}{W}'))
        self.assertIsNotNone(t.mana_plan('{3}{W}{W}'))

    def test_abrade_artifact_and_creature_modes(self):
        for artifact in (True, False):
            t = table('Abrade')
            mana(t)
            target = t.add(1, 'mana_rock') if artifact else t.add(1, 'unit', 2, 3)
            self.assertTrue(cast(t, 'Abrade', target=target))
            self.assertIsNone(t.owner(target))
            self.assertTrue(any(e['event'] == 'resolution' for e in t.log))

    def test_vindicate_land(self):
        t = table('Vindicate')
        mana(t)
        land = t.add(1, 'land')
        self.assertTrue(cast(t, 'Vindicate', target=land))
        self.assertIsNone(t.owner(land))

    def test_dark_ritual_mana_and_zone(self):
        t = table('Dark Ritual')
        t.land_play('Swamp#1')
        self.assertTrue(cast(t, 'Dark Ritual'))
        self.assertEqual(t.floating.count('B'), 3)
        self.assertEqual(t.zones.locations['Dark Ritual#1'], 'graveyard')

    def test_demonic_tutor_to_hand(self):
        t = table('Demonic Tutor')
        mana(t)
        before = len(t.hand)
        self.assertTrue(cast(t, 'Demonic Tutor'))
        self.assertEqual(len(t.hand), before + 1)
        self.assertTrue(any(e['event'] == 'search' for e in t.log))

    def test_enlightened_tutor_top_artifact_or_enchantment(self):
        t = table('Enlightened Tutor')
        mana(t)
        self.assertTrue(cast(t, 'Enlightened Tutor'))
        typ = t.carddata[t.cards[t.library[-1]]['name']]['type_line']
        self.assertTrue('Artifact' in typ or 'Enchantment' in typ)

    def test_vampiric_tutor_life_and_top(self):
        t = table('Vampiric Tutor')
        mana(t)
        life = t.players[0].life
        self.assertTrue(cast(t, 'Vampiric Tutor'))
        self.assertEqual(t.players[0].life, life - 2)

    def test_anointed_procession_multiplies_creatures_and_treasure(self):
        t = table('Anointed Procession')
        permanent(t, 'Anointed Procession')
        self.assertEqual(len(t.token('Warrior', 1, 1)), 2)
        self.assertEqual(len(t.treasure()), 2)

    def test_impact_tremors_triggers_for_each_token(self):
        t = table('Impact Tremors', 'Anointed Procession')
        permanent(t, 'Impact Tremors')
        permanent(t, 'Anointed Procession')
        life = t.players[1].life
        t.token('Warrior', 1, 1)
        self.assertEqual(t.players[1].life, life - 2)

    def test_carrion_feeder_sacrifices_without_mana(self):
        t = table('Carrion Feeder')
        feeder = permanent(t, 'Carrion Feeder')
        token = t.token('Warrior', 1, 1)[0]
        self.assertTrue(t.sacrifice(feeder, token))
        self.assertIsNone(t.owner(token))
        self.assertEqual(feeder.plus_counters, 1)

    def test_ophiomancer_upkeep_condition(self):
        t = table('Ophiomancer')
        permanent(t, 'Ophiomancer')
        t.sideboard_upkeep()
        self.assertEqual(sum('Snake' in getattr(x, 'subtypes', ()) for x in t.units(0)), 1)
        t.sideboard_upkeep()
        self.assertEqual(sum('Snake' in getattr(x, 'subtypes', ()) for x in t.units(0)), 1)

    def test_venerated_stormsinger_death_drains_all(self):
        t = table('Venerated Stormsinger')
        permanent(t, 'Venerated Stormsinger')
        token = t.token('Warrior', 1, 1)[0]
        life = t.players[1].life
        t.remove(token, 'sacrifice', 'test', 0)
        self.assertEqual(t.players[1].life, life - 1)

    def test_b4_impact_path(self):
        t = table('Impact Tremors', bracket='B4')
        permanent(t, 'Impact Tremors')
        life = t.players[1].life
        t.token('Warrior', 1, 1)
        self.assertEqual(t.players[1].life, life - 1)

    def test_gamble_search_then_random_discard(self):
        t = table('Gamble')
        mana(t)
        self.assertTrue(cast(t, 'Gamble'))
        self.assertEqual(len(t.hand), 0)
        self.assertTrue(any(e['event'] == 'search' for e in t.log))

    def test_helping_hand_returns_eligible_tapped(self):
        t = table('Helping Hand')
        u = permanent(t, 'Viscera Seer')
        key = t.ids[u.uid]
        t.remove(u, 'sacrifice', 'test', 0)
        self.assertNotIn(key, t.hand)
        self.assertTrue(cast(t, 'Helping Hand', target=key))
        returned = next(x for x in t.units(0) if t.ids.get(x.uid) == key)
        self.assertTrue(returned.tapped)

    def test_vandalblast_overload_is_one_sided(self):
        t = table('Vandalblast')
        mana(t)
        own = t.add(0, 'mana_rock')
        a, b = t.add(1, 'mana_rock'), t.add(2, 'mana_rock')
        self.assertTrue(cast(t, 'Vandalblast'))
        self.assertIsNone(t.owner(a))
        self.assertIsNone(t.owner(b))
        self.assertEqual(t.owner(own), 0)

    def test_jeskas_will_both_with_commander(self):
        t = table("Jeska's Will")
        mana(t)
        self.assertTrue(t.cast_action(t.cmd))
        before = len(t.exiled_playable)
        self.assertTrue(cast(t, "Jeska's Will"))
        self.assertEqual(len(t.exiled_playable), before + 3)
        self.assertGreater(t.floating.count('R'), 0)

    def test_dawn_gift_and_expiration(self):
        t = table("Dawn's Truce")
        mana(t)
        u = permanent(t, 'Viscera Seer')
        self.assertTrue(cast(t, "Dawn's Truce", mode='gift'))
        self.assertEqual(u.shield, 'indestructible')
        self.assertFalse(t.legal(u, 'exile', 1))
        t.finish()
        self.assertTrue(t.legal(u, 'exile', 1))

    def test_flare_requires_nontoken_white_for_free(self):
        t = table('Flare of Fortitude', 'Adeline, Resplendent Cathar')
        token = t.token('Soldier', 1, 1, ('white',))[0]
        self.assertFalse(cast(t, 'Flare of Fortitude', mode='free'))
        u = permanent(t, 'Adeline, Resplendent Cathar')
        self.assertTrue(t.cast_action('Flare of Fortitude#1', mode='free'))
        self.assertIsNone(t.owner(u))
        self.assertEqual(t.owner(token), 0)
        self.assertTrue(t.life_locked())

    def test_blood_artist_and_venerated_distinguish_deaths(self):
        t = table('Blood Artist', 'Venerated Stormsinger')
        permanent(t, 'Blood Artist')
        permanent(t, 'Venerated Stormsinger')
        enemy = t.add(1, 'unit', 2, 2)
        before = [p.life for p in t.players]
        t.remove(enemy, 'destroy', 'test', 0)
        self.assertEqual(t.players[0].life, before[0] + 2)
        self.assertEqual(sum(p.life for p in t.players[1:]), sum(before[1:]) - 4)

    def test_marionette_artifact_death(self):
        t = table('Marionette Apprentice')
        permanent(t, 'Marionette Apprentice')
        treasure = t.treasure()[0]
        life = t.players[1].life
        t.remove(treasure, 'sacrifice', 'mana', 0)
        self.assertEqual(t.players[1].life, life - 1)

    def test_ojer_and_solphim_amplify_damage_not_loss(self):
        t = table('Ojer Axonil, Deepest Might', 'Solphim, Mayhem Dominus', 'Impact Tremors')
        ojer = permanent(t, 'Ojer Axonil, Deepest Might')
        permanent(t, 'Solphim, Mayhem Dominus')
        permanent(t, 'Impact Tremors')
        before = t.players[1].life
        t.token('Warrior', 1, 1)
        self.assertEqual(t.players[1].life, before - 8)
        before = t.players[1].life
        t.hit_all(1)
        self.assertEqual(t.players[1].life, before - 1)
        t.remove(ojer, 'destroy', 'test', 1)
        self.assertTrue(any(getattr(x, 'ojer_back', False) for x in t.lands()))

    def test_bloodghast_landfall_returns(self):
        t = table('Bloodghast')
        u = permanent(t, 'Bloodghast')
        key = t.ids[u.uid]
        t.remove(u, 'sacrifice', 'test', 0)
        t.land_play('Mountain#1')
        self.assertTrue(any(t.ids.get(x.uid) == key for x in t.units(0)))

    def test_gravecrawler_requires_zombie(self):
        t = table('Gravecrawler', 'Carrion Feeder')
        u = permanent(t, 'Gravecrawler')
        t.remove(u, 'sacrifice', 'test', 0)
        t.exiled_playable.append('Gravecrawler#1')
        self.assertFalse(t.cast_action('Gravecrawler#1'))
        permanent(t, 'Carrion Feeder')
        self.assertTrue(t.cast_action('Gravecrawler#1'))

    def test_gravecrawler_altar_loop_uses_real_casts_and_deaths(self):
        for bracket in ('B3', 'B4'):
            with self.subTest(bracket=bracket):
                t = table('Gravecrawler', 'Carrion Feeder', 'Phyrexian Altar',
                          'Blood Artist', bracket=bracket)
                crawler = permanent(t, 'Gravecrawler')
                permanent(t, 'Carrion Feeder')
                permanent(t, 'Phyrexian Altar')
                permanent(t, 'Blood Artist')
                before = sum(p.life for p in t.players[1:])
                t.play_gravecrawler_loop()
                self.assertLess(sum(p.life for p in t.players[1:]), before)
                self.assertFalse(t.exiled_playable)

    def test_gravecrawler_loop_can_finish_but_not_during_combat(self):
        t = table('Gravecrawler', 'Carrion Feeder', 'Phyrexian Altar', 'Blood Artist')
        for name in ('Gravecrawler', 'Carrion Feeder', 'Phyrexian Altar', 'Blood Artist'):
            permanent(t, name)
        for p in t.players[1:]:
            p.life = 2
        t.phase = 'combat'
        t.play_gravecrawler_loop()
        self.assertIsNone(t.winner)
        t.phase = 'main'
        t.play_gravecrawler_loop()
        self.assertEqual(t.winner, 0)

    def test_gravecrawler_does_not_loop_without_another_zombie(self):
        t = table('Gravecrawler', 'Phyrexian Altar', 'Blood Artist')
        permanent(t, 'Gravecrawler')
        permanent(t, 'Phyrexian Altar')
        permanent(t, 'Blood Artist')
        before = [p.life for p in t.players]
        t.play_gravecrawler_loop()
        self.assertEqual(before, [p.life for p in t.players])
        self.assertTrue(any(t.name(u) == 'Gravecrawler' for u in t.units(0)))

    def test_gravecrawler_plunderer_and_free_outlet(self):
        t = table('Gravecrawler', 'Carrion Feeder', 'Pitiless Plunderer')
        permanent(t, 'Gravecrawler')
        permanent(t, 'Carrion Feeder')
        permanent(t, 'Pitiless Plunderer')
        before = len(t.players[0].board)
        t.play_gravecrawler_loop()
        self.assertGreater(len(t.players[0].board), before)
        self.assertTrue(any(t.name(u) == 'Gravecrawler' for u in t.units(0)))

    def test_gravecrawler_warren_needs_sustainable_life(self):
        t = table('Gravecrawler', 'Warren Soultrader', 'Elas il-Kor, Sadistic Pilgrim')
        permanent(t, 'Gravecrawler')
        permanent(t, 'Warren Soultrader')
        permanent(t, 'Elas il-Kor, Sadistic Pilgrim')
        t.phase = 'post'
        before = [p.life for p in t.players]
        t.play_gravecrawler_loop()
        self.assertLess(sum(p.life for p in t.players[1:]), sum(before[1:]))
        # The last sacrifice can end the game before the next entry gains life.
        self.assertGreaterEqual(t.players[0].life, before[0] - 1)

    def test_gravecrawler_ashnod_does_not_supply_black(self):
        t = table('Gravecrawler', 'Carrion Feeder', "Ashnod's Altar", 'Blood Artist')
        permanent(t, 'Gravecrawler')
        permanent(t, 'Carrion Feeder')
        permanent(t, "Ashnod's Altar")
        permanent(t, 'Blood Artist')
        for source, _ in t.mana_sources():
            source.tapped = True
        before = [p.life for p in t.players]
        t.play_gravecrawler_loop()
        self.assertEqual(before, [p.life for p in t.players])

    def test_forsaken_miner_recovers_on_crime(self):
        t = table('Forsaken Miner', 'Vindicate')
        u = permanent(t, 'Forsaken Miner')
        t.remove(u, 'sacrifice', 'test', 0)
        enemy = t.add(1, 'unit', 2, 2)
        self.assertTrue(cast(t, 'Vindicate', target=enemy))
        self.assertTrue(any(t.name(x) == 'Forsaken Miner' for x in t.units(0)))

    def test_braids_sacrifices_each_upkeep(self):
        t = table('Braids, Cabal Minion')
        permanent(t, 'Braids, Cabal Minion')
        token = t.token('Warrior', 1, 1)[0]
        t.active = 0
        t.sideboard_upkeep()
        self.assertIsNone(t.owner(token))
        t.active = 1
        lands = t.players[1].lands = 3
        t.sideboard_upkeep()
        self.assertEqual(t.players[1].lands, lands - 1)

    def test_mox_amber_requires_legend(self):
        t = table('Mox Amber')
        mox = permanent(t, 'Mox Amber')
        self.assertFalse(any(x is mox for x, _ in t.mana_sources()))
        mana(t)
        self.assertTrue(t.cast_action(t.cmd))
        self.assertTrue(any(x is mox for x, _ in t.mana_sources()))

    def test_mox_opal_requires_three_artifacts(self):
        t = table('Mox Opal')
        mox = permanent(t, 'Mox Opal')
        self.assertFalse(any(x is mox for x, _ in t.mana_sources()))
        t.treasure()
        t.treasure()
        self.assertTrue(any(x is mox for x, _ in t.mana_sources()))

    def test_mox_diamond_discards_land(self):
        t = table('Mox Diamond')
        t.hand.append('Mountain#1')
        mox = permanent(t, 'Mox Diamond')
        self.assertNotIn('Mountain#1', t.hand)
        self.assertTrue(any(x is mox for x, _ in t.mana_sources()))

    def test_chrome_mox_imprints_colored_nonartifact(self):
        t = table('Chrome Mox')
        t.hand.append('Viscera Seer#1')
        mox = permanent(t, 'Chrome Mox')
        self.assertEqual(t.zones.locations['Viscera Seer#1'], 'exile')
        self.assertEqual(tuple(mox.imprint_colors), ('B',))

    def test_blade_historian_grants_double_strike_in_combat(self):
        t = table('Blade Historian')
        permanent(t, 'Blade Historian')
        u = permanent(t, 'Viscera Seer')
        u.entered = 0
        t.combat(0)
        hits = [e for e in t.log if e['event'] == 'damage' and e.get('source') == u.uid]
        self.assertEqual(len(hits), 2)

    def test_karlach_adds_combat_without_attacking(self):
        t = table('Karlach, Fury of Avernus')
        k = permanent(t, 'Karlach, Fury of Avernus')
        u = permanent(t, 'Viscera Seer')
        k.tapped = True
        u.entered = 0
        t.combat(0)
        hits = [e for e in t.log if e['event'] == 'damage' and e.get('source') == u.uid]
        self.assertGreaterEqual(len(hits), 2)

    def test_venerated_mobilize_in_combat(self):
        t = table('Venerated Stormsinger')
        u = permanent(t, 'Venerated Stormsinger')
        u.entered = 0
        t.combat(0)
        self.assertTrue(any(e['event'] == 'trigger_queued' and
                            'Venerated Stormsinger mobilize' in e.get('ability', '') for e in t.log))

    def test_iroas_prevents_attacking_creature_damage(self):
        t = table('Iroas, God of Victory')
        permanent(t, 'Iroas, God of Victory')
        u = permanent(t, 'Viscera Seer')
        enemy = t.add(1, 'unit', 4, 4)
        t.attacking[u.uid] = 1
        self.assertEqual(t.combat_damage_amount(enemy, u, 4), 0)

    def test_stridehangar_adds_thopter_to_treasure(self):
        t = table('Stridehangar Automaton')
        permanent(t, 'Stridehangar Automaton')
        t.treasure()
        self.assertTrue(any('Thopter' in getattr(x, 'subtypes', ()) and
                            'artifact' in x.card_types for x in t.units(0)))

    def test_ring_cast_protection_and_burden(self):
        t = table('The One Ring')
        ring = permanent(t, 'The One Ring')
        self.assertTrue(t.damage_prevented(0))
        t.activate_utility()
        self.assertTrue(ring.tapped)
        self.assertEqual(ring.burden, 1)
        t.active = 1
        t.sideboard_upkeep()
        self.assertEqual(ring.burden, 1)
        t.active = 0
        t.sideboard_upkeep()
        self.assertEqual(ring.burden, 2)

    def test_aggravated_assault_pays_for_extra_combat(self):
        t = table('Aggravated Assault')
        permanent(t, 'Aggravated Assault')
        mana(t)
        u = permanent(t, 'Viscera Seer')
        u.entered = 0
        t.phase = 'post'
        t.play_post_main()
        self.assertTrue(any(e['event'] == 'additional_combat' and
                            e.get('source') == 'Aggravated Assault' for e in t.log))

    def test_mayor_blocks_opponent_commander_choice(self):
        t = table('Mayor Tong of Chin Village')
        permanent(t, 'Mayor Tong of Chin Village')
        self.assertFalse(t.commander_wanted(1, 3))

    def test_ranger_silences_noncreature_answers(self):
        t = table('Ranger-Captain of Eos')
        ranger = permanent(t, 'Ranger-Captain of Eos')
        t.ranger_lock = True
        t.remove(ranger, 'sacrifice', 'Ranger-Captain of Eos', 0)
        t.players[1].answers['counter'] = 1
        t.players[1].mana = 5
        self.assertFalse(t.answer(1, 'counter', 'test'))

    def test_simian_exiles_for_red_when_it_unlocks_cast(self):
        t = table('Simian Spirit Guide')
        t.land_play('Plains#1')
        t.land_play('Swamp#1')
        t.hand.extend(['Simian Spirit Guide#1', 'Rising of the Day#1'])
        t.play_main(False)
        self.assertEqual(t.zones.locations['Simian Spirit Guide#1'], 'exile')

    def test_swiftfoot_equips_with_one_mana(self):
        t = table('Swiftfoot Boots')
        boots = permanent(t, 'Swiftfoot Boots')
        u = permanent(t, 'Viscera Seer')
        mana(t)
        t.activate_utility()
        self.assertEqual(boots.attached_to, u.uid)
        self.assertIn('hexproof', u.traits)

    def test_bolas_citadel_uses_life_for_top_spell(self):
        t = table("Bolas's Citadel")
        permanent(t, "Bolas's Citadel")
        t.library.append('Viscera Seer#1')
        t.zones.move('Viscera Seer#1', 'library')
        before = t.players[0].life
        t.play_citadel_top()
        self.assertTrue(any(t.name(x) == 'Viscera Seer' for x in t.units(0)))
        self.assertEqual(t.players[0].life, before - 1)

    def test_redirect_requires_legal_alternative(self):
        t = table('Redirect Lightning', 'Adeline, Resplendent Cathar')
        mana(t)
        own = permanent(t, 'Adeline, Resplendent Cathar')
        own.plus_counters = 6
        t.refresh_board()
        enemy = t.add(1, 'unit', 4, 4)
        t.hand.append('Redirect Lightning#1')
        self.assertFalse(t.cast_action('Redirect Lightning#1', mode='redirect'))
        self.assertFalse(t.targeted(1, own, 'exile'))
        self.assertEqual(t.owner(own), 0)
        self.assertIsNone(t.owner(enemy))


    def test_bartolome_sacrifices_artifact_but_not_itself(self):
        t = table('Bartolomé del Presidio')
        u = permanent(t, 'Bartolomé del Presidio')
        treasure = t.treasure()[0]
        self.assertTrue(t.sacrifice(u, treasure))
        self.assertEqual(u.plus_counters, 1)
        self.assertFalse(t.sacrifice(u, u))

    def test_battle_angels_myriad_and_damage_rewards(self):
        t = table('Battle Angels of Tyr')
        u = permanent(t, 'Battle Angels of Tyr')
        u.entered = 0
        t.players[1].stock = 20
        t.players[2].stock = 20
        t.players[3].stock = 20
        t.combat(0)
        self.assertTrue(any(e['event'] == 'trigger_queued' and
                            'Battle Angels of Tyr myriad' == e.get('ability') for e in t.log))
        self.assertTrue(any(e['event'] == 'trigger_queued' and
                            'Battle Angels of Tyr damage' == e.get('ability') for e in t.log))

    def test_bowmasters_enter_and_extra_draw_amass(self):
        t = table('Orcish Bowmasters')
        t.add(1, 'unit', 2, 2)
        permanent(t, 'Orcish Bowmasters')
        armies = [u for u in t.units(0) if 'Army' in getattr(u, 'subtypes', ())]
        self.assertEqual(len(armies), 1)
        self.assertEqual(armies[0].plus_counters, 1)
        t.note('draw_resources', player=1, amount=2)
        self.assertEqual(armies[0].plus_counters, 3)

    def test_ranger_tutors_and_protects_payoff(self):
        t = table('Ranger-Captain of Eos')
        ranger = permanent(t, 'Ranger-Captain of Eos')
        self.assertTrue(any(t.cards[k]['cost'] <= 1 and
                            t.cards[k]['kind'] == 'unit' for k in t.hand))
        mana(t)
        t.players[1].mana = 3
        self.assertTrue(t.cast_action(t.cmd))
        self.assertIsNone(t.owner(ranger))
        self.assertTrue(t.ranger_lock)
        t.players[1].answers['counter'] = 1
        self.assertFalse(t.answer(1, 'counter', 'test'))

    def test_mox_diamond_without_land_does_not_enter(self):
        t = table('Mox Diamond')
        self.assertTrue(cast(t, 'Mox Diamond'))
        self.assertEqual(t.zones.locations['Mox Diamond#1'], 'graveyard')
        self.assertFalse(t.has_card('Mox Diamond'))

    def test_vandalblast_single_target_respects_indestructible(self):
        t = table('Vandalblast')
        mana(t)
        target = t.add(1, 'mana_rock', traits=('indestructible',))
        self.assertTrue(cast(t, 'Vandalblast', target=target))
        self.assertEqual(t.owner(target), 1)

    def test_redirect_life_cost_and_no_legal_target(self):
        t = table('Redirect Lightning')
        own = permanent(t, 'Viscera Seer')
        own.plus_counters = 8
        t.refresh_board()
        for land in t.lands():
            land.tapped = True
        t.land_play('Mountain#1')
        t.hand.append('Redirect Lightning#1')
        before = t.players[0].life
        self.assertTrue(t.targeted(1, own, 'exile'))
        self.assertEqual(t.players[0].life, before)
        own = t.return_card('Viscera Seer#1')
        own.plus_counters = 8
        t.refresh_board()
        t.add(1, 'unit', 3, 3)
        self.assertFalse(t.targeted(1, own, 'exile'))
        self.assertEqual(t.players[0].life, before - 5)

    def test_forge_replacement_and_noncombat_source(self):
        t = table('Ojer Axonil, Deepest Might', 'Impact Tremors')
        permanent(t, 'Ojer Axonil, Deepest Might')
        permanent(t, 'Impact Tremors')
        before = t.players[1].life
        t.token('Warrior', 1, 1)
        self.assertEqual(t.players[1].life, before - 4)
        self.assertGreaterEqual(t.red_noncombat, 4)

    def test_solplhim_indestructible_cost(self):
        t = table('Solphim, Mayhem Dominus')
        u = permanent(t, 'Solphim, Mayhem Dominus')
        mana(t)
        t.hand.extend(['Viscera Seer#1', 'Rising of the Day#1'])
        t.try_protection([u], 'destroy')
        self.assertIn('indestructible', u.traits)
        self.assertEqual(len(t.hand), 0)

    def test_citadel_sacrifices_ten_nonlands(self):
        t = table("Bolas's Citadel")
        permanent(t, "Bolas's Citadel")
        for _ in range(10):
            t.token('Warrior', 1, 1)
        t.players[1].life = 10
        life = t.players[2].life
        t.activate_citadel()
        self.assertEqual(t.players[2].life, life - 10)
        self.assertFalse(t.units(0))

    def test_ojer_land_transforms_after_red_damage(self):
        t = table('Ojer Axonil, Deepest Might', 'Impact Tremors')
        u = permanent(t, 'Ojer Axonil, Deepest Might')
        t.remove(u, 'destroy', 'test', 1)
        permanent(t, 'Impact Tremors')
        for _ in range(4):
            t.token('Warrior', 1, 1)
        mana(t)
        next(x for x in t.lands() if getattr(x, "ojer_back", False)).tapped = False
        t.activate_utility()
        self.assertTrue(any(t.name(x) == 'Ojer Axonil, Deepest Might' for x in t.units(0)))

    def test_helping_hand_rejects_large_creature(self):
        t = table('Helping Hand')
        u = permanent(t, 'Aurelia, the Warleader')
        key = t.ids[u.uid]
        t.remove(u, 'destroy', 'test', 1)
        self.assertFalse(cast(t, 'Helping Hand', target=key))



if __name__ == '__main__':
    unittest.main()

