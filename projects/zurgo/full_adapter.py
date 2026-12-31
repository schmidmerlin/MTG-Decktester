"""Full-list Zurgo development path on the existing Python Lab engine."""
from .zurgo_defense import ZurgoDefenseRules
from .review_adapter import ReviewedPilot, b3, b4, records, submitted, run_table
from .integration_resources import ResourceRules
from .integration_lands import LandAbilities
from .integration_abilities import AbilityRules
from .integration_rules import EventRules
from .integration_combat import CombatRules, AJANI, SEPH, ROOM
from .integration_cards import CardRules, FELL, MALAKIR, ELSPETH
from .integration_spells import SpellRules, SPELLS, RESPONSES
from .review_mana import BASE, FETCH, TYPES


class FullPilot(ZurgoDefenseRules, ResourceRules, LandAbilities, AbilityRules, SpellRules, CardRules, CombatRules, EventRules, ReviewedPilot):
    def prepare_full(self, data, names):
        self.init_events()
        self.init_cards()
        self.carddata = data
        self.floating = []
        self.attacking = {}
        self.belladonna_counts = {}
        self.opponent_land_colors = set()
        self.long_traits = {}
        self.cast_face = 0
        self.attacked_count = 0
        self.used_abilities = set()
        self.city_blessing = False
        self.graveyard = []
        self.arena_haste = False
        self.prevented_step = set()
        self.resolving_state = False
        cards = records(data, names)
        for record in cards.values():
            if self.land_face(record['name']) != record['name']:
                record['kind'] = 'land'
        for key in cards:
            self.zones.move(key, 'command' if key == next(iter(cards)) else 'library')
        self.prepare(cards)

    def receive(self, key, source):
        self.zones.move(key, 'hand')
        return super().receive(key, source)

    @staticmethod
    def land_face(name):
        return {FELL: 'Fell Mire', MALAKIR: 'Malakir Mire',
                'Fell the Profane': 'Fell Mire',
                'Malakir Rebirth': 'Malakir Mire'}.get(name, name)

    def add(self, i, kind, power=0, tough=0, traits=(), commander=False, token=False):
        x = super().add(i, kind, power, tough, traits, commander, token)
        if not hasattr(self, '_piece_owners'):
            self._piece_owners = {}
        self._piece_owners[id(x)] = i
        # Lab opponents have abstract permanents. Preserve an explicit mana
        # value for effects such as Despark, independent of current buffs.
        if i != 0:
            x.mana_value = (max(1, min(7, power)) if kind == 'unit' else
                            {'mana_rock': 2, 'engine': 4, 'part': 3, 'stax': 3,
                             'gear': 2, 'land': 0}.get(kind, 3))
        return x

    def owner(self, piece):
        if not hasattr(self, '_piece_owners'):
            return super().owner(piece)
        if id(piece) in self._piece_owners:
            return self._piece_owners[id(piece)]
        return super().owner(piece)

    def target_score(self, i, x, threats=None):
        owner = self.owner(x)
        if owner is None or owner == i or owner not in self.live():
            return float('-inf')
        if threats is not None and owner not in threats:
            return float('-inf')
        return super().target_score(i, x, threats)

    def refresh_board(self):
        super().refresh_board()
        gallery = any('gallery' in getattr(x, 'doors', ()) for x in self.permanents_named(ROOM))
        units = self.units(0)
        if len(self.pieces(0)) >= 10:
            self.city_blessing = True
        for x in units:
            if gallery:
                base_power = len(units) if self.name(x) == 'Adeline, Resplendent Cathar' else x.base_power
                x.power += len(units) - base_power
                x.tough += len(units) - x.base_tough
            x.power += self.temp_power.get(x.uid, 0) - getattr(x, 'minus_counters', 0)
            x.tough -= getattr(x, 'minus_counters', 0)
            x.traits = tuple(dict.fromkeys(x.traits + tuple(self.temp_traits.get(x.uid, ()))
                                          + tuple(self.long_traits.get(x.uid, ()))))
        for gear in self.permanents_named('Skullclamp'):
            target = next((u for u in units if u.uid == gear.attached_to), None)
            if target:
                target.power += 1
                target.tough -= 1
        for x in self.players[0].board:
            if self.name(x) == 'Lightning Greaves':
                x.attached_to = getattr(x, 'attached_to', 0)

    def damage_prevented(self, i):
        return i == 0 and self.life_locked() or super().damage_prevented(i)

    def can_block(self, a, b):
        if getattr(b, 'cant_block', False):
            return False
        if 'fear' in a.traits and not ({'black'} & set(b.traits) or 'artifact' in b.card_types):
            return False
        if 'protection_humans' in a.traits and 'Human' in getattr(b, 'subtypes', ()):
            return False
        return super().can_block(a, b)


    def attack_willingness(self, i, x):
        if i != 0:
            return super().attack_willingness(i, x)
        # The shared default attacks with every creature. Zurgo needs to
        # preserve engine pieces and blockers when an attack has no payoff.
        payoffs = ('Zurgo Stormrender', 'Aurelia, the Warleader',
                   'Hero of Bladehold', 'Hammers of Moradin', 'Mardu Siegebreaker',
                   'Stadium Headliner', 'Voice of Victory', 'Myrel, Shield of Argive',
                   'Arabella, Abandoned Doll', 'General Kreat, the Boltbringer')
        if self.name(x) in payoffs or 'firebending' in getattr(x, 'subtypes', ()):
            return 100
        if 'vigilance' in x.traits or x.token:
            return 85
        return 35 if self.value(x) >= 6 else 65

    def state_actions(self):
        if self.resolving_state:
            return
        self.resolving_state = True
        try:
            while True:
                dead = [x for x in self.players[0].board if not x.phased and
                        (x.kind == 'unit' and x.tough <= 0 or
                         x.kind == 'walker' and getattr(x, 'loyalty', 0) <= 0)]
                if not dead:
                    break
                self.remove_many([(x, 'die', 'state_based_action', 0) for x in dead])
            self.legend_rule()
        finally:
            self.resolving_state = False

    def resolve_pending(self):
        if self.event_depth or self.resolving:
            return
        self.state_actions()
        super().resolve_pending()
        self.state_actions()

    def after_attackers(self, i, attacks):
        if i == 0:
            self.attacked_count = len(attacks)
        return super().after_attackers(i, attacks)

    def reset_turn(self):
        self.belladonna_counts.clear()
        self.death_counts.clear()
        self.entered_tokens.clear()
        self.life_gained_turn = False
        self.aurelia_used.clear()
        self.walker_used.clear()
        self.cast_noncreature.clear()
        self.first_spells.clear()
        self.attacked_count = 0
        self.used_abilities.clear()
        self.extra_combats = 0

    def start(self, i):
        self.reset_turn()
        return super().start(i)

    def finish(self):
        super().finish()
        for player in self.players:
            for x in player.board:
                amount = getattr(x, 'temporary_minus', 0)
                if amount:
                    x.power += amount
                    x.tough += amount
                    x.temporary_minus = 0
        self.temp_power.clear()
        self.temp_traits.clear()
        for x in self.players[0].board:
            x.minus_counters = getattr(x, 'minus_counters', 0)
            x.cant_block = False
            x.shield = ''
            if hasattr(x, 'rebirth'):
                x.rebirth = False
        self.prevention.clear()
        self.refresh_board()

    def untap_own(self):
        p = self.players[0]
        p.turns += 1
        if self.life_lock_until is not None and p.turns >= self.life_lock_until:
            self.life_lock_until = None
        self.long_traits.clear()
        for x in p.board:
            x.phased = False
            if getattr(x, 'exerted', False):
                x.exerted = False
            else:
                x.tapped = False
        self.floating.clear()
        self.refresh_board()

    def preserves_response(self, cost, tax=0):
        """Check a real mana payment before committing a main-phase spell."""
        if self.players[0].turns < 3 or not self.units(0):
            return True
        # Reserve mana only for protection that can protect a useful permanent.
        # Redirects need an incoming targeted effect and are not blanket shields.
        valuable = any(self.value(u) >= 5 for u in self.units(0))
        if not valuable:
            return True
        responses = [self.cards[k]['name'] for k in self.hand
                     if self.cards[k]['name'] in (
                         'Boros Charm', 'Flawless Maneuver', 'Clever Concealment',
                         "Teferi's Protection", 'Grand Crescendo',
                         'Malakir Rebirth // Malakir Mire')]
        if not responses:
            return True
        # A free protection spell needs no reserved mana.
        if 'Flawless Maneuver' in responses and any(x.commander for x in self.units(0)):
            return True
        plan = self.mana_plan(cost, tax)
        if plan is None:
            return True  # alternative mana costs are handled by the caller
        sources, rest = plan
        saved = self.floating
        try:
            for source, _ in sources:
                source.tapped = True
            self.floating = rest
            return any(
                self.can_convoke(self.card_cost(n)) is not None if n == 'Clever Concealment'
                else self.mana_plan(self.card_cost(n).replace('{X}', '{0}')) is not None
                for n in responses)
        finally:
            self.floating = saved
            for source, _ in sources:
                source.tapped = False

    def allow_main_cast(self, name):
        return True

    def play_main(self, allow_land=True):
        land_played = False
        for _ in range(100):
            p = self.players[0]
            if not p.alive or self.winner is not None:
                break
            available = self.hand + self.exiled_playable
            lands = [k for k in available if self.cards[k]['kind'] == 'land' and
                     (self.land_face(self.cards[k]['name']) == self.cards[k]['name'] or
                      p.lands < 4 or self.mana_plan(self.card_cost(self.cards[k]['name'])) is None)]
            if allow_land and not land_played and lands:
                have = {c for x in self.lands() for c in self.land_mana(x)}
                wanted = {c for k in available for c in self.card_cost(self.cards[k]['name']) if c in 'WBR'}
                def land_score(k):
                    face = self.land_face(self.cards[k]['name'])
                    if face in FETCH:
                        colors = set().union(*(set(BASE.get(self.land_face(q.rsplit('#', 1)[0]), ''))
                            for q in self.library
                            if set(TYPES.get(self.land_face(q.rsplit('#', 1)[0]), ())) & set(FETCH[face])))
                    else:
                        colors = set(BASE.get(face, ''))
                    return (len(colors & wanted - have), len(colors & wanted), face not in FETCH)
                k = max(lands, key=land_score)
                if self.land_play(k):
                    (self.hand if k in self.hand else self.exiled_playable).remove(k)
                    land_played = True
            self.activate_walkers()
            self.activate_room()
            options = []
            commander = (self.zones.locations.get(self.cmd) == 'command'
                         and not any(x.commander for x in self.units(0)))
            for k in self.hand + self.exiled_playable + ([self.cmd] if commander else []):
                name = self.cards[k]['name']
                if not self.allow_main_cast(name):
                    continue
                if self.cards[k]['kind'] == 'land' and self.land_face(name) == name:
                    continue
                if name in RESPONSES:
                    continue
                if name in SPELLS and name != 'Grand Crescendo' and not self.choose_spell_target(name):
                    continue
                if name in ('Swords to Plowshares', 'Path to Exile', 'Anguished Unmaking',
                            'Dire Tactics', 'Despark', FELL):
                    target = self.choose_spell_target(name)
                    if target and self.value(target) < 6:
                        continue
                face = 1 if name == ROOM and len(self.units(0)) >= 5 else 0
                x = min(5, max(0, p.mana - 2)) if name == 'Grand Crescendo' else 0
                if name == 'Grand Crescendo' and x < 2:
                    continue
                cost = self.card_cost(name, face).replace('{X}', '{%d}' % x)
                tax = 2 * p.cmd_casts if k == self.cmd else 0
                full_cost = cost + ('{%d}' % tax if tax else '')
                if (self.mana_plan(cost, tax) is None and not self.arena_plan(name, full_cost)
                        and not self.extra_mana_plan(full_cost)):
                    continue
                if k != self.cmd and not self.preserves_response(cost, tax):
                    continue
                score = (15 if name in ('Sol Ring', 'Arcane Signet') and p.turns < 4 else
                         12 if k == self.cmd else 10 if name in
                         ('Mondrak, Glory Dominus', 'Isshin, Two Heavens as One',
                          'Rising of the Day', "Warleader's Call", ELSPETH) else
                         7 if name in SPELLS else 8 if self.cards[k]['kind'] == 'engine' else 5)
                adjust = getattr(self, 'main_action_score', None)
                if adjust is not None:
                    score = adjust(k, score)
                options.append((score, k, face, x))
            observer = getattr(self, 'observe_main_choice', None)
            if observer is not None:
                observer(options, max(options) if options else None)
            if not options:
                break
            _, k, face, x = max(options)
            if not self.cast_action(k, face=face, x=x):
                break
        self.equip_greaves()
        self.activate_equipment()

    def own_turn(self):
        self.active = 0
        self.phase = 'main'
        self.reset_turn()
        self.untap_own()
        with self.event_batch():
            for siege in self.permanents_named('Windcrag Siege'):
                if getattr(siege, 'mode', 'Mardu') == 'Jeskai':
                    self.queue_ability(siege, 'Windcrag Siege: Jeskai',
                        lambda: self.token('Goblin', 1, 1, ('red',), types=('Goblin',),
                                           traits=('lifelink', 'haste')))
        self.draw('turn')
        if not self.players[0].alive:
            return
        self.play_main()
        self.floating.clear()
        self.sync_mana()
        if self.winner is None:
            self.phase = 'combat'
            self.combat(0)
        if self.winner is None:
            self.phase = 'post'
            # One land drop per turn, including both main phases.
            self.play_post_main()
        self.phase = 'end'
        self.floating.clear()
        self.exiled_playable.clear()
        with self.event_batch():
            for x in list(self.players[0].board):
                if self.name(x) == 'Ocelot Pride' and self.life_gained_turn:
                    self.queue_ability(x, 'Ocelot Pride', self.ocelot_end)
            for x in list(self.units(0)):
                if getattr(x, 'delayed', False):
                    self.push('Delayed sacrifice', lambda u=x: self.remove(u, 'sacrifice', 'end_step', 0)
                              if self.owner(u) == 0 else None)
        self.refresh_board()
        while len(self.hand) > 7:
            excess_land = len(self.lands()) >= 5
            k = max(self.hand, key=lambda k: (
                self.cards[k]['kind'] == 'land' and excess_land,
                self.cards[k]['kind'] != 'land', self.cards[k]['cost']))
            self.discard_from_hand(k, 'maximum_hand_size')
        self.check()

    def play_post_main(self):
        self.tactical_finish()
        self.activate_facebreaker()
        self.play_main(allow_land=False)
        for _ in range(5):
            if not self.activate_facebreaker():
                break
            self.play_main(allow_land=False)
        self.activate_walkers()
        self.activate_room()
        self.equip_greaves()
        self.activate_equipment()
        self.activate_extra()
        self.land_hand_actions()

    def activate_equipment(self):
        for gear in self.permanents_named('Skullclamp'):
            if gear.uid in self.used_abilities:
                continue
            choices = [u for u in self.units(0) if u.token and u.tough == 1 and u.uid != gear.attached_to
                       and 'shroud' not in u.traits]
            if choices and self.pay_mana('{1}', why='equip:Skullclamp'):
                self.used_abilities.add(gear.uid)
                gear.attached_to = choices[0].uid
                self.refresh_board()
                self.state_actions()

    def refresh_equipment(self):
        pass

    def ocelot_end(self):
        self.token('Cat', 1, 1, ('white',), types=('Cat',))
        if len(self.players[0].board) >= 10:
            self.city_blessing = True
        if getattr(self, 'city_blessing', False):
            originals = [x for x in self.entered_tokens if self.owner(x) == 0]
            for x in originals:
                self.copy_token(x)

    def note(self, event, **kw):
        return super().note(event, **kw)


class FullB3(FullPilot, b3.Table):
    pass


class FullB4(FullPilot, b4.High):
    pass


def full_game(bracket, seed, *, limit=30, seat=0):
    """Execute the submitted list, with no substitutions."""
    data, zones = submitted()
    names = zones['Commander'] + zones['Maindeck']
    if bracket == 'B3':
        cfg = b3.calibrated()
        pod = b3.sample_profiles(seed, cfg)[1:]
        cls = FullB3
    elif bracket == 'B4':
        cfg = b4.High.default_config()
        pod = [b4.plan(seed, i)['kind'] for i in range(3)]
        cls = FullB4
    else:
        raise ValueError(bracket)
    cfg.limit = limit
    table = cls(['pilot', *pod], seed, cfg)
    if bracket == 'B4':
        table.setup()
    table.prepare_full(data, names)
    return run_table(table, bracket, seat, limit, fixture='submitted-zurgo-development')
