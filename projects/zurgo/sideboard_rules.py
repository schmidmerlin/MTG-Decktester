"""Zurgo sideboard extensions to the existing Python Lab pilot.

Only the sideboard adapter imports this module. Statistical use requires the
separate pool gate and executable evidence for every selected card.
"""
from itertools import product
from contextlib import contextmanager
import re

from .full_adapter import FullPilot, FullB3, FullB4, b3, b4, run_table
from .integration_spells import SPELLS, REMOVAL, RESPONSES
from .sideboard_preflight import load_pool, require_ready
from .opponent_objects import OpponentObjects
from .opponent_representation import OpponentRepresentation, BLUE_SPELLS

BOARD_SPELLS = {
    'Abrade', 'Dark Ritual', 'Demonic Tutor', 'Enlightened Tutor',
    'Gamble', 'Vampiric Tutor', 'Helping Hand', 'Vindicate', 'Vandalblast',
    "Jeska's Will", "Dawn's Truce", 'Flare of Fortitude', 'Redirect Lightning', 'Pyroblast', 'Red Elemental Blast',
}
TARGETED = {'Abrade', 'Vindicate', 'Vandalblast'}
# Names in the Lab's counter pool whose spells are blue. Unknown names are
# deliberately not inferred from their ability to counter a spell.
BLUE_COUNTERS = {'Counterspell', 'Arcane Denial', 'Negate', 'Mana Drain',
                 'An Offer You Can’t Refuse', 'Dovin’s Veto'}
# Extend the same spell dispatch used by the base pilot.
SPELLS.update(BOARD_SPELLS)
REMOVAL.update(TARGETED)
RESPONSES.update({"Dawn's Truce", 'Flare of Fortitude', 'Redirect Lightning'})


class SideboardRules(OpponentRepresentation, OpponentObjects):
    def prepare_sideboard(self, data, names):
        super().prepare_full(data, names)
        for k, record in self.cards.items():
            if record['name'] in BOARD_SPELLS:
                record['kind'] = 'spell'
        self.init_opponent_objects()
        self.board_mana = {}
        self.board_used = set()

    def allow_main_cast(self, name):
        if name == 'Archivist of Oghma':
            return False  # Keep flash available until an end step.
        if name in ('Pyroblast', 'Red Elemental Blast'):
            return any(c.zone == 'battlefield' and 'U' in c.colors
                       for c in self.spell_candidates(name))
        if name == 'Enlightened Tutor' or name == 'Vampiric Tutor':
            return bool(self.tutor_candidates(name)) and (
                not self.hand or self.players[0].mana >= 3)
        if name == 'Dark Ritual':
            return any(self.cards[k]['name'] not in BOARD_SPELLS and
                       self.mana_plan(self.card_cost(self.cards[k]['name'])) is None
                       for k in self.hand if self.cards[k]['kind'] != 'land')
        if name == 'Helping Hand':
            return bool(self.reanimation_candidates())
        return super().allow_main_cast(name)

    def legal(self, x, mode, actor):
        if actor != 0 and self.owner(x) == 0 and getattr(self, 'board_hexproof', False):
            return False
        return super().legal(x, mode, actor)

    def life_locked(self):
        return getattr(self, 'board_life_lock', False) or super().life_locked()

    def damage_prevented(self, seat):
        protected = getattr(self, 'ring_protected_until', None)
        return (seat == 0 and protected is not None and
                self.players[0].turns < protected) or super().damage_prevented(seat)

    def try_protection(self, targets, mode):
        valuable = [x for x in targets if self.owner(x) == 0 and self.value(x) >= 3]
        if mode == 'destroy':
            for source in self.permanents_named('Solphim, Mayhem Dominus'):
                if source in targets and 'indestructible' not in source.traits:
                    self.protect_solphim(source)
        if valuable and mode in ('destroy', 'exile'):
            for k in list(self.hand):
                n = self.cards[k]['name']
                if n == 'Flare of Fortitude':
                    white = [u for u in self.units(0) if not u.token and 'white' in u.traits]
                    choice = 'free' if white and min(map(self.value, white)) <= 5 else None
                    if self.cast_action(k, mode=choice):
                        return True
                if n == "Dawn's Truce":
                    if self.cast_action(k, mode='gift' if mode == 'destroy' else None):
                        return True
        return super().try_protection(targets, mode)

    def noncombat_amount(self, source, seat, amount):
        if source is None or amount <= 0 or seat == 0:
            return amount
        colors = set(getattr(source, 'traits', ())) | set(
            self.carddata.get(self.name(source), {}).get('colors', ()))
        red = bool(colors & {'red', 'R'})
        if red:
            power = max((u.power for u in self.permanents_named('Ojer Axonil, Deepest Might')),
                        default=0)
            amount = max(amount, power)
        return amount * (2 ** len(self.permanents_named('Solphim, Mayhem Dominus')))

    def hit_all(self, amount, *, damage=False, source=None):
        if not damage or source is None:
            return super().hit_all(amount, damage=damage, source=source)
        for i in self.live():
            if i != 0 and not self.damage_prevented(i):
                dealt = self.noncombat_amount(source, i, amount)
                self.record_red_damage(source, dealt)
                self.change_life(i, -dealt)
        self.note('zurgo_effect', amount=amount, damage=True, source=self.name(source))

    def ping(self, source):
        opponents = [i for i in self.live() if i != 0]
        if opponents:
            i = min(opponents, key=lambda j: self.players[j].life)
            dealt = self.noncombat_amount(source, i, 1)
            self.record_red_damage(source, dealt)
            self.change_life(i, -dealt)
            self.note('zurgo_ping', source=self.name(source), target=i)

    def record_red_damage(self, source, amount):
        colors = set(getattr(source, 'traits', ())) | set(
            self.carddata.get(self.name(source), {}).get('colors', ()))
        if colors & {'red', 'R'}:
            self.red_noncombat = getattr(self, 'red_noncombat', 0) + amount

    def prevent_unit_damage(self, target, source):
        return (self.owner(target) == 0 and target.uid in self.attacking
                and self.has_card('Iroas, God of Victory')) or super().prevent_unit_damage(target, source)

    def own_turn(self):
        self.foreign_land_played = False
        self.board_combat_index = 0
        return super().own_turn()

    def play_post_main(self):
        super().play_post_main()
        self.activate_citadel()
        for _ in range(20):
            if self.winner is not None or not self.has_card('Aggravated Assault'):
                return
            if not self.units(0) or self.mana_plan('{3}{R}{R}') is None:
                return
            if not self.pay_mana('{3}{R}{R}', why='Aggravated Assault'):
                return
            for u in self.units(0):
                u.tapped = False
            self.note('additional_combat', source='Aggravated Assault')
            self.phase = 'combat'
            self.combat(0)
            self.phase = 'post'
            if self.winner is None:
                self.play_main(allow_land=False)
        raise RuntimeError('Aggravated Assault loop exceeded diagnostic limit')

    def can_block(self, attacker, blocker):
        if ('shadow' in attacker.traits) != ('shadow' in blocker.traits):
            return False
        return super().can_block(attacker, blocker)

    def token(self, *args, **kwargs):
        artifact = 'Artifact' in kwargs.get('types', ())
        amount = kwargs.pop('amount', 1)
        made = self.create_board_tokens(artifact, *args, amount=amount, **kwargs)
        return made

    def create_board_tokens(self, artifact, *args, amount=1, **kwargs):
        multiplier = 2 ** len(self.permanents_named('Anointed Procession'))
        create = super().token
        with self.event_batch():
            made = [x for _ in range(multiplier * amount) for x in create(*args, **kwargs)]
            if artifact:
                for x in made:
                    x.card_types.add('artifact')
                if made and self.has_card('Stridehangar Automaton'):
                    for _ in range(multiplier * len(self.permanents_named('Stridehangar Automaton'))):
                        made.extend(create('Thopter', 1, 1, traits=('flying',),
                                           types=('Thopter', 'Artifact'),
                                           delayed=kwargs.get('delayed', False),
                                           attacking=kwargs.get('attacking')))
                    for x in made:
                        if 'Thopter' in getattr(x, 'subtypes', ()):
                            x.card_types.add('artifact')
            return made

    def mana_plan(self, cost, tax=0):
        # Feasibility probes use the minimum legal X. Actual X payments
        # must pass the chosen numeric cost.
        cost = cost.replace('{X}', '{0}')
        symbols = re.findall(r'\{([^}]+)\}', cost)
        hybrid = [s for s in symbols if '/' in s]
        if not hybrid:
            return super().mana_plan(cost, tax)
        if any(set(s.split('/')) - set('WBR') for s in hybrid):
            raise ValueError('Unsupported hybrid cost: ' + cost)
        for colors in product(*(s.split('/') for s in hybrid)):
            candidate = cost
            for symbol, color in zip(hybrid, colors):
                candidate = candidate.replace('{' + symbol + '}', '{' + color + '}', 1)
            plan = super().mana_plan(candidate, tax)
            if plan is not None:
                return plan
        return None

    def mana_sources(self):
        result = super().mana_sources()
        for x in self.players[0].board:
            if x.tapped or x.phased:
                continue
            name = self.name(x)
            colors = ()
            if name == 'Chrome Mox':
                colors = tuple(getattr(x, 'imprint_colors', ()))
            elif name == 'Mox Diamond':
                colors = tuple('WBR')
            elif name == 'Mox Opal':
                if sum('artifact' in p.card_types for p in self.pieces(0)) >= 3:
                    colors = tuple('WBR')
            elif name == 'Mox Amber':
                colors = tuple(sorted({c for p in self.pieces(0)
                    if 'Legendary' in self.carddata.get(self.name(p), {}).get('type_line', '')
                    and ({'creature', 'planeswalker'} & p.card_types)
                    for c in self.carddata[self.name(p)].get('colors', ()) if c in 'WBR'}))
            if colors and not any(p is x for p, _ in result):
                result.append((x, colors))
        return result

    def tutor_candidates(self, name):
        if name == 'Enlightened Tutor':
            return [k for k in self.library if {'Artifact', 'Enchantment'} &
                    set(self.carddata[self.cards[k]['name']]['type_line'].split(' — ')[0].split())]
        return list(self.library)

    def tutor_choice(self, name):
        candidates = self.tutor_candidates(name)
        if not candidates:
            return None
        priorities = ['Skullclamp', 'Phyrexian Altar', 'Goblin Bombardment',
                      'Purphoros, God of the Forge', 'Pitiless Plunderer', 'Isshin, Two Heavens as One']
        present = {self.name(x) for x in self.pieces(0)}
        return max(candidates, key=lambda k: (
            self.cards[k]['name'] not in present,
            -priorities.index(self.cards[k]['name']) if self.cards[k]['name'] in priorities else -20,
            -self.cards[k]['cost']))

    def reanimation_candidates(self):
        return [k for k, zone in self.zones.locations.items()
                if zone == 'graveyard' and k in self.cards
                and self.cards[k]['cost'] <= 3
                and 'Creature' in self.carddata[self.cards[k]['name']]['type_line'].split(' // ')[0]]

    def spell_candidates(self, name):
        if name in ('Pyroblast', 'Red Elemental Blast'):
            return [c for c in self.opponent_cards if self.opponent_response_target(c, name)]
        if name in TARGETED:
            choices = []
            for x in self.pieces():
                if self.owner(x) == 0:
                    continue
                if name == 'Abrade':
                    if x.kind != 'unit' and 'artifact' not in x.card_types:
                        continue
                    if self.legal(x, 'exile', 0):
                        choices.append(x)
                elif name == 'Vandalblast':
                    if 'artifact' in x.card_types and self.legal(x, 'exile', 0):
                        choices.append(x)
                elif self.legal(x, 'exile', 0):
                    choices.append(x)
            return choices
        return super().spell_candidates(name)

    def choose_spell_target(self, name):
        if name in BOARD_SPELLS - TARGETED:
            if name in ('Demonic Tutor', 'Enlightened Tutor', 'Gamble', 'Vampiric Tutor'):
                return self.tutor_choice(name)
            if name == 'Helping Hand':
                return max(self.reanimation_candidates(), key=lambda k: self.cards[k]['cost'], default=None)
            return True
        return super().choose_spell_target(name)

    def mana_available_after(self, cost, other):
        plan = self.mana_plan(cost)
        if plan is None:
            return False
        sources, rest = plan
        old_floating = self.floating
        tapped = [(source, source.tapped) for source, _ in sources]
        try:
            for source, _ in sources:
                source.tapped = True
            self.floating = list(rest)
            return self.mana_plan(other) is not None
        finally:
            for source, was_tapped in tapped:
                source.tapped = was_tapped
            self.floating = old_floating

    def preserves_response(self, cost, tax=0):
        if not super().preserves_response(cost, tax):
            return False
        key_payoffs = ('Grim Hireling', 'Professional Face-Breaker', 'Zurgo Stormrender',
                       'Purphoros, God of the Forge', 'Isshin, Two Heavens as One')
        if self.players[0].turns < 3 or not any(
                u.commander or self.name(u) in key_payoffs or self.value(u) >= 5
                for u in self.units(0)):
            return True
        full_cost = cost + ('{%d}' % tax if tax else '')
        for key in self.hand:
            name = self.cards[key]['name']
            if name not in ("Dawn's Truce", 'Flare of Fortitude'):
                continue
            if name == 'Flare of Fortitude' and any(
                    not u.token and 'white' in u.traits for u in self.units(0)):
                continue
            response = self.card_cost(name)
            if self.mana_plan(response) is not None and not self.mana_available_after(full_cost, response):
                return False
        return True

    def ragavan_cast_mode(self):
        """Prefer the permanent R cast unless an immediate hit earns the dash."""
        from types import SimpleNamespace
        dash_cost = '{1}{R}'
        if self.mana_plan(dash_cost) is None or not self.preserves_response(dash_cost):
            return 'normal'
        monkey = SimpleNamespace(traits=('red',), power=2, tough=1,
                                 card_types={'creature'}, subtypes={'Monkey', 'Pirate'})
        ready = [u for u in self.units(0) if self.ready(u) and u.power > 0]

        def connects(unit, seat):
            return (not self.damage_prevented(seat)
                    and self.attack_affordable(0, self.attack_tax(seat))
                    and not any(not b.tapped and self.can_block(unit, b)
                                for b in self.units(seat)))

        extra_trigger = False
        for seat in self.live():
            if seat == 0 or not connects(monkey, seat):
                continue
            if self.players[seat].life <= monkey.power:
                extra_trigger = True
                break
            unique_hit = not any(connects(u, seat) for u in ready)
            if unique_hit and (self.has_card('Grim Hireling')
                               or self.has_card('Professional Face-Breaker')):
                extra_trigger = True
                break
            # In a late-game empty hand, an immediate exile/treasure can
            # provide access when no other attacker can connect.
            if (unique_hit and self.players[0].turns >= 5
                    and not any(self.cards[k]['name'] != 'Ragavan, Nimble Pilferer'
                                for k in self.hand)
                    and not any(self.has_card(n) for n in
                                ('Skullclamp', 'Esper Sentinel', 'Professional Face-Breaker'))):
                extra_trigger = True
                break
        if not extra_trigger:
            return 'normal'

        # A competing spell may be cast with R but stranded by dash.
        for key in self.hand + ([self.cmd] if not any(u.commander for u in self.units(0)) else []):
            name = self.cards[key]['name']
            if name == 'Ragavan, Nimble Pilferer' or self.cards[key]['kind'] == 'land':
                continue
            cost = self.card_cost(name).replace('{X}', '{0}')
            if key == self.cmd:
                cost += '{%d}' % (2 * self.players[0].cmd_casts)
            if self.mana_available_after('{R}', cost) and not self.mana_available_after(dash_cost, cost):
                return 'normal'
        return 'dash'

    def cast_action(self, key, **kwargs):
        name = self.cards[key]['name']
        if (name == 'Ragavan, Nimble Pilferer' and 'mode' not in kwargs
                and not self.foreign_payment and self.active == 0
                and getattr(self, 'phase', None) == 'main'):
            if self.ragavan_cast_mode() == 'dash':
                kwargs['mode'] = 'dash'
        if name in ('Zurgo Stormrender', 'Aggravated Assault', 'Bolas\x27s Citadel',
                    'Anointed Procession', 'Purphoros, God of the Forge') and self.active == 0 and (
                key == self.cmd or key in self.hand or key in self.exiled_playable) and (
                self.mana_plan(self.card_cost(name), 2 * self.players[0].cmd_casts
                               if key == self.cmd else 0) is not None):
            rangers = self.permanents_named('Ranger-Captain of Eos')
            if rangers and any(self.players[i].mana >= 1 for i in self.live() if i != 0):
                self.remove(rangers[0], 'sacrifice', 'Ranger-Captain of Eos', 0)
                self.ranger_lock = True
        if name in ('Pyroblast', 'Red Elemental Blast'):
            candidates = self.spell_candidates(name)
            # Pyroblast can legally target nonblue objects, but cannot remove
            # them. Prefer a useful blue permanent when choosing autonomously.
            blue = [c for c in candidates if 'U' in c.colors]
            def blast_value(c):
                piece = next((x for x in self.pieces()
                              if getattr(x, 'opponent_card', None) is c), None)
                return (self.target_score(0, piece) + 2 * (piece.kind in ('engine', 'part'))
                        if piece is not None else 0)
            target = kwargs.get('target') or (max(blue, key=blast_value) if blue else None)
            if target not in candidates:
                return False
            kwargs['target'] = target
        if name == 'Redirect Lightning' and not getattr(self, 'redirect_window', False):
            return False
        if name == 'Gravecrawler' and self.zones.locations.get(key) == 'graveyard' and not any(
                'Zombie' in getattr(u, 'subtypes', ()) for u in self.units(0)):
            return False
        if name == 'Vandalblast' and 'mode' not in kwargs:
            artifacts = [x for x in self.pieces() if self.owner(x) != 0
                         and 'artifact' in x.card_types]
            if len(artifacts) >= 2 and self.mana_plan('{4}{R}') is not None:
                kwargs['mode'] = 'overload'
        if name == 'Flare of Fortitude' and kwargs.get('mode') == 'free':
            victims = [u for u in self.units(0) if not u.token and 'white' in u.traits]
            if not victims:
                return False
        if name == 'Jeska\x27s Will' and 'mode' not in kwargs:
            kwargs['mode'] = self.jeskas_mode(key)
        if name == 'Helping Hand':
            kwargs['target'] = kwargs.get('target') or self.choose_spell_target(name)
            if kwargs['target'] not in self.reanimation_candidates():
                return False
        if name == 'Abrade':
            target = kwargs.get('target') or self.choose_spell_target(name)
            if target is None:
                return False
            kwargs['target'] = target
            kwargs['mode'] = kwargs.get('mode') or (
                'destroy' if 'artifact' in target.card_types else 'damage')
        previous = getattr(self, 'board_cast_mode', None)
        previous_key = getattr(self, 'board_cast_key', None)
        self.board_cast_mode = kwargs.get('mode')
        self.board_cast_key = key
        try:
            return super().cast_action(key, **kwargs)
        finally:
            self.board_cast_mode = previous
            self.board_cast_key = previous_key

    def jeskas_mode(self, key):
        """Prefer mana when it unlocks another spell after paying for Will."""
        if any(u.commander for u in self.units(0)):
            return 'both'
        payment = self.mana_plan(self.card_cost("Jeska's Will"))
        opponents = [i for i in self.live() if i != 0]
        red = max((self.players[i].stock for i in opponents), default=0)
        if payment is None or not red:
            return 'cards'
        sources, rest = payment
        saved = self.floating
        try:
            for source, _ in sources:
                source.tapped = True
            self.floating = list(rest)
            choices = [k for k in self.hand if k != key and self.cards[k]['kind'] != 'land']
            if self.zones.locations.get(self.cmd) == 'command':
                choices.append(self.cmd)
            for candidate in choices:
                name = self.cards[candidate]['name']
                cost = self.card_cost(name).replace('{X}', '{0}')
                tax = 2 * self.players[0].cmd_casts if candidate == self.cmd else 0
                if self.mana_plan(cost, tax) is not None:
                    continue
                self.floating = list(rest) + list('R' * red)
                unlocks = self.mana_plan(cost, tax) is not None
                self.floating = list(rest)
                if unlocks:
                    return 'mana'
            return 'cards'
        finally:
            self.floating = saved
            for source, _ in sources:
                source.tapped = False

    @contextmanager
    def stack_frame(self, label, controller, target=None):
        with super().stack_frame(label, controller, target) as frame:
            if controller == 0 and label != 'targeted effect' and target is not None and self.owner(target) not in (None, 0):
                self.commit_crime()
            yield frame

    def commit_crime(self):
        for key, zone in list(self.zones.locations.items()):
            if zone != 'graveyard' or key not in self.cards or self.cards[key]['name'] != 'Forsaken Miner':
                continue
            def recover(k=key):
                if self.zones.locations.get(k) == 'graveyard' and self.pay_mana('{B}', why='Forsaken Miner'):
                    self.return_card(k)
            with self.event_batch():
                self.push('Forsaken Miner', recover)

    def targeted(self, i, x, mode='exile'):
        if i != 0 and self.owner(x) == 0 and self.value(x) >= 5:
            key = next((k for k in self.hand if self.cards[k]['name'] == 'Redirect Lightning'), None)
            scope = self.removal_spec(i)[0]
            choices = [u for u in self.pieces() if self.owner(u) in self.live() and self.owner(u) != 0
                       and (scope in ('any', 'unavailable') or scope in u.card_types)
                       and self.legal(u, mode, i)]
            if key and choices:
                self.redirect_window = True
                try:
                    if self.cast_action(key, mode='redirect'):
                        target = self.choose_target(0, choices)
                        self.note('redirect', old=x.uid, new=target.uid, source='Redirect Lightning')
                        super().targeted(i, target, mode)
                        return False
                finally:
                    self.redirect_window = False
        return super().targeted(i, x, mode)

    def pay_spell(self, name, cost, why, x=0):
        permission = getattr(self, 'foreign_payment', None)
        if name == 'Ragavan, Nimble Pilferer' and getattr(self, 'board_cast_mode', None) == 'dash':
            return self.pay_mana('{1}{R}', why=why)
        if permission:
            if permission == 'free_turn':
                cost = cost.replace('{X}', '{0}')
                return self.pay_mana('', why=why)
            if permission == 'persistent':
                # Mana may be spent as though it were mana of any colour.
                import re
                symbols = re.findall(r'\{([^}]+)\}', cost)
                total = sum(int(s) if s.isdigit() else 1 for s in symbols if s != 'X')
                return self.pay_mana('{%d}' % total, why=why)
        mode = getattr(self, 'board_cast_mode', None)
        if getattr(self, 'citadel_casting', False):
            mv = self.carddata[name]['cmc']
            if self.life_locked() or self.players[0].life <= mv + 3:
                return False
            self.change_life(0, -int(mv))
            return True
        if name == 'Redirect Lightning':
            if self.mana_plan('{3}{R}') is not None:
                cost = '{3}{R}'
            elif self.players[0].life > 5 and not self.life_locked() and self.pay_mana('{R}', why=why):
                self.change_life(0, -5)
                return True
            else:
                return False
        if name == 'Vandalblast' and mode == 'overload':
            cost = '{4}{R}'
        if name == 'Flare of Fortitude' and mode == 'free':
            victims = [u for u in self.units(0) if not u.token and 'white' in u.traits]
            if not victims:
                return False
            victim = min(victims, key=self.value)
            return self.sacrifice_for_cost(victim, name)
        return super().pay_spell(name, cost, why, x)

    def resolve_spell(self, name, target=None, *, mode=None, x=0, targets=()):
        if name not in BOARD_SPELLS:
            return super().resolve_spell(name, target, mode=mode, x=x, targets=targets)
        if name in ('Pyroblast', 'Red Elemental Blast'):
            if target in self.spell_candidates(name):
                self.resolve_opponent_blast(target)
        elif name == 'Vandalblast' and mode == 'overload':
            self.remove_many([(u, 'destroy', name, 0) for u in self.pieces()
                              if self.owner(u) != 0 and 'artifact' in u.card_types])
        elif name in TARGETED:
            if target not in self.spell_candidates(name):
                return
            if name == 'Abrade' and mode == 'damage':
                if self.intercept(0, 'removal', [target]):
                    return
                target.damage += 3
                if target.damage >= target.tough:
                    self.remove(target, 'destroy', name, 0)
            else:
                self.targeted(0, target, 'destroy')
        elif name == "Jeska's Will":
            if mode in ('mana', 'both'):
                opponents = [i for i in self.live() if i != 0]
                if opponents:
                    count = max(self.players[i].stock for i in opponents)
                    self.floating.extend('R' * count)
                    self.sync_mana()
            if mode in ('cards', 'both'):
                for _ in range(min(3, len(self.library))):
                    k = self.library.pop()
                    self.zones.move(k, 'exile')
                    self.exiled_playable.append(k)
                    self.note('exile_playable', source=name, card=k)
        elif name == 'Redirect Lightning':
            return  # The enclosing targeted window applies the new target.
        elif name in ("Dawn's Truce", 'Flare of Fortitude'):
            self.board_hexproof = True
            if name == 'Flare of Fortitude':
                self.board_life_lock = True
            if name == 'Flare of Fortitude' or mode == 'gift':
                for u in self.pieces(0):
                    u.shield = 'indestructible'
            if name == "Dawn's Truce" and mode == 'gift':
                opponents = [i for i in self.live() if i != 0]
                if opponents:
                    self.players[max(opponents, key=lambda i: self.players[i].life)].stock += 1
        elif name == 'Dark Ritual':
            self.floating.extend('BBB')
            self.sync_mana()
        elif name == 'Helping Hand':
            if target in self.reanimation_candidates():
                self.return_card(target, tapped=True)
        else:
            chosen = self.tutor_choice(name)
            if chosen:
                self.library.remove(chosen)
                self.r.shuffle(self.library)
                if name in ('Enlightened Tutor', 'Vampiric Tutor'):
                    self.library.append(chosen)
                else:
                    self.receive(chosen, name)
                self.note('search', source=name, card=chosen)
            if name == 'Gamble' and self.hand:
                self.discard_from_hand(self.r.choice(self.hand), name)
            if name == 'Vampiric Tutor':
                self.change_life(0, -2)

    def treasure(self):
        multiplier = 2 ** len(self.permanents_named('Anointed Procession'))
        create = super().treasure
        with self.event_batch():
            made = [x for _ in range(multiplier) for x in create()]
            if self.has_card('Stridehangar Automaton'):
                thopters = self.token('Thopter', 1, 1, traits=('flying',), types=('Thopter',))
                for x in thopters:
                    x.card_types.add('artifact')
            return made

    def ranger_tutor_score(self, key):
        """Prefer immediate card/tempo payoffs over redundant sacrifice outlets."""
        name = self.cards[key]['name']
        early = self.players[0].turns <= 4
        if name == 'Esper Sentinel':
            return 9 if early else 6
        if name == 'Ocelot Pride':
            return 9 if self.life_gained_turn or self.has_card('Warleader\'s Call') else 7
        if name == 'Stadium Headliner':
            return 8 if self.has_card('Zurgo Stormrender') else 7
        if name == 'Ragavan, Nimble Pilferer':
            return 7 if any(not self.units(i) for i in self.live() if i != 0) else 5
        if name == 'Viscera Seer':
            return 6 if not self.has_card('Viscera Seer') else 3
        if name == 'Carrion Feeder':
            return 4
        return 2

    def entered(self, entering):
        with self.event_batch():
            super().entered(entering)
            name = self.name(entering)
            for source in list(self.pieces(0)):
                n = self.name(source)
                if n == 'Mirkwood Bats' and entering.token and self.owner(entering) == 0:
                    self.queue_ability(source, n, lambda: self.hit_all(1))
                if entering.kind == 'unit' and n == 'Impact Tremors':
                    for _ in range(self.trigger_count(source)):
                        self.push(n, lambda s=source: self.hit_all(1, damage=True, source=s))
            if name == 'Marionette Apprentice':
                def fabricate():
                    if self.owner(entering) != 0:
                        return
                    if len(self.units(0)) >= 3:
                        entering.plus_counters = getattr(entering, 'plus_counters', 0) + 1
                        self.refresh_board()
                    else:
                        self.token('Servo', 1, 1, types=('Servo', 'Artifact'))
                self.queue_ability(entering, 'Fabricate', fabricate)
            elif name == 'Ranger-Captain of Eos':
                def search():
                    choices = [k for k in self.library if self.cards[k]['cost'] <= 1 and
                               'Creature' in self.carddata[self.cards[k]['name']]['type_line'].split(' // ')[0]]
                    if choices:
                        k = max(choices, key=self.ranger_tutor_score)
                        self.library.remove(k)
                        self.note('reveal', card=k, source=name)
                        self.receive(k, name)
                    self.r.shuffle(self.library)
                self.queue_ability(entering, name, search)
            elif name == 'Orcish Bowmasters':
                self.queue_ability(entering, name, lambda: self.bowmasters_ping(entering))
            elif name == 'The One Ring' and self.ids.get(entering.uid) == getattr(self, 'board_cast_key', None):
                self.sideboard_cast_ring_entry(entering)

    def bowmasters_ping(self, source):
        targets = [x for x in self.units() if self.owner(x) != 0 and self.legal(x, 'exile', 0)]
        if targets:
            x = self.choose_target(0, targets)
            if not self.intercept(0, 'removal', [x]):
                x.damage += 1
                if x.damage >= x.tough:
                    self.remove(x, 'destroy', 'Orcish Bowmasters', 0)
        with self.event_batch():
            armies = [x for x in self.units(0) if 'Army' in getattr(x, 'subtypes', ())]
            if not armies:
                armies = self.token('Orc Army', 1, 1, ('black',), types=('Orc', 'Army'))
                for army in armies:
                    army.base_power = army.base_tough = 0
            if armies:
                armies[0].plus_counters = getattr(armies[0], 'plus_counters', 0) + 1
                self.refresh_board()

    def remove_many(self, events):
        events = list(events)
        sources = [(x, self.name(x), self.trigger_count(x)) for x in self.pieces(0)]
        before = [(self.owner(x), x.kind == 'unit', 'artifact' in x.card_types) for x, *_ in events]
        with self.event_batch():
            results = super().remove_many(events)
            for (x, mode, cause, actor), (owner, unit, artifact), ok in zip(events, before, results):
                if ok and mode == 'sacrifice' and owner == 0 and x.token:
                    for source, name, count in sources:
                        if name == 'Mirkwood Bats':
                            for _ in range(count):
                                self.push(name, lambda: self.hit_all(1))
                if ok and mode != 'phase':
                    external = self.foreign_keys.get(self.ids.get(x.uid)) if owner == 0 else getattr(x, 'opponent_card', None)
                    if external is not None:
                        destination = ('exile' if mode == 'exile' else 'hand' if mode == 'bounce' else 'graveyard')
                        self.opponent_move(external, 'ceased' if x.token and owner != 0 else destination)
                if not ok or mode not in ('destroy', 'sacrifice', 'die', 'legend'):
                    continue
                for source, name, count in sources:
                    for _ in range(count):
                        if name == 'Blood Artist' and unit:
                            self.push(name, self.drain_one)
                        elif name == 'Zulaport Cutthroat' and owner == 0 and unit:
                            self.push(name, lambda: (self.hit_all(1), self.gain_life(1)))
                        elif name == 'Venerated Stormsinger' and unit:
                            self.push(name, lambda: (self.hit_all(1), self.gain_life(1)))
                        elif name == 'Marionette Apprentice' and owner == 0 and source is not x and (unit or artifact):
                            self.push(name, lambda: self.hit_all(1))
                key = self.ids.get(x.uid)
                if owner == 0 and unit and key and self.zones.locations.get(key) == 'graveyard':
                    if self.cards[key]['name'] == 'Ojer Axonil, Deepest Might':
                        self.push('Ojer Axonil', lambda k=key: self.ojer_land(k))
        return results

    def ojer_land(self, key):
        if self.zones.locations.get(key) != 'graveyard':
            return
        x = self.add(0, 'land')
        self.ids[x.uid] = key
        x.card_types = {'land'}
        x.ojer_back = True
        x.tapped = True
        self.zones.move(key, 'battlefield')
        self.players[0].lands += 1
        self.sync_mana()

    def put_tutored_on_battlefield(self, key, source):
        """Resolve a legal direct library-to-board tutor target.

        The calling effect chooses a legal target and handles any shuffle or
        other instructions. Effects requiring special entry handling must
        implement that handling in their own game path.
        """
        if key not in self.library:
            return None
        self.library.remove(key)
        permanent = self.create_card(key)
        self.note('tutor_to_board', card=key, source=source)
        return permanent

    def create_card(self, key):
        name = self.cards[key]['name']
        if name == 'Ojer Axonil, Deepest Might':
            face = self.face_data(name)
            x = self.add(0, 'unit', int(face['power']), int(face['toughness']),
                         self.face_traits(face))
            self.ids[x.uid] = key
            x.card_types = {'creature'}
            x.subtypes = {'God'}
            self.zones.move(key, 'battlefield')
            self.refresh_board()
            self.entered(x)
            return x
        x = super().create_card(key)
        if name == 'Dauthi Voidwalker':
            x.base_traits += ('shadow',)
            self.refresh_board()
        if name == 'Chrome Mox':
            choices = [k for k in self.hand if not
                       {'Artifact', 'Land'} & set(self.carddata[self.cards[k]['name']]['type_line'].split(' — ')[0].split())
                       and self.carddata[self.cards[k]['name']].get('colors')]
            if choices:
                k = min(choices, key=lambda q: self.cards[q]['cost'])
                x.imprint_colors = self.carddata[self.cards[k]['name']]['colors']
                self.hand.remove(k)
                self.zones.move(k, 'exile')
        if name == 'Swiftfoot Boots':
            x.kind = 'gear'
            x.card_types = {'artifact'}
        if name == 'Mox Diamond':
            lands = [k for k in self.hand if self.cards[k]['kind'] == 'land']
            if lands:
                self.discard_from_hand(lands[0], name)
            else:
                self.remove(x, 'die', 'Mox Diamond replacement', 0)
        return x

    def land_mana(self, piece):
        if getattr(piece, 'ojer_back', False):
            return ('R',)
        return super().land_mana(piece)

    def refresh_board(self):
        super().refresh_board()
        for x in self.units(0):
            extra = []
            if 'Thopter' in getattr(x, 'subtypes', ()):
                bonus = len(self.permanents_named('Stridehangar Automaton'))
                x.power += bonus
                x.tough += bonus
            if self.name(x) == 'Bloodghast' and any(
                    self.players[i].life <= 10 for i in self.live() if i != 0):
                extra.append('haste')
            if any(g.attached_to == x.uid for g in self.permanents_named('Swiftfoot Boots')):
                extra.extend(('haste', 'hexproof'))
            if x.uid in self.attacking:
                if self.has_card('Blade Historian'):
                    extra.append('double')
                if self.has_card('Iroas, God of Victory'):
                    extra.append('menace')
            elif self.has_card('Iroas, God of Victory'):
                extra.append('menace')
            x.traits = tuple(dict.fromkeys(x.traits + tuple(extra)))
        for x in self.permanents_named('Iroas, God of Victory'):
            devotion = sum((self.carddata.get(self.name(p), {}).get('mana_cost') or '').count('{R}') +
                           (self.carddata.get(self.name(p), {}).get('mana_cost') or '').count('{W}') +
                           (self.carddata.get(self.name(p), {}).get('mana_cost') or '').count('{R/W}')
                           for p in self.pieces(0))
            x.kind = 'unit' if devotion >= 7 else 'engine'

    def start(self, i):
        result = super().start(i)
        self.sideboard_upkeep()
        return result

    def sideboard_upkeep(self):
        with self.event_batch():
            for source in self.permanents_named('Braids, Cabal Minion'):
                seat = self.active
                self.queue_ability(source, 'Braids, Cabal Minion', lambda i=seat: self.sideboard_braids(i))
            for source in self.permanents_named('Ophiomancer'):
                def snake():
                    if not any('Snake' in getattr(x, 'subtypes', ()) for x in self.units(0)):
                        self.token('Snake', 1, 1, ('black',), traits=('deathtouch',), types=('Snake',))
                if not any('Snake' in getattr(x, 'subtypes', ()) for x in self.units(0)):
                    self.queue_ability(source, 'Ophiomancer', snake)
            for source in self.permanents_named('The One Ring') if self.active == 0 else ():
                def burden(s=source):
                    s.burden = getattr(s, 'burden', 0) + 1
                    self.change_life(0, -s.burden)
                self.queue_ability(source, 'The One Ring upkeep', burden)

    def untap_own(self):
        result = super().untap_own()
        self.sideboard_upkeep()
        return result

    def sacrifice(self, outlet, victim, color='B'):
        name = self.name(outlet)
        if name not in ('Carrion Feeder', 'Bartolomé del Presidio'):
            return super().sacrifice(outlet, victim, color)
        if self.owner(outlet) != 0 or self.owner(victim) != 0 or (
                victim.kind != 'unit' and not
                (name == 'Bartolomé del Presidio' and 'artifact' in victim.card_types)):
            return False
        if name == 'Bartolomé del Presidio' and victim is outlet:
            return False
        with self.event_batch():
            if not self.remove(victim, 'sacrifice', name, 0):
                return False
            if self.owner(outlet) == 0:
                outlet.plus_counters = getattr(outlet, 'plus_counters', 0) + 1
                self.refresh_board()
        return True

    def activate_sideboard_artifacts(self):
        super().activate_utility()
        for ring in self.permanents_named('The One Ring'):
            if not ring.tapped and (len(self.hand) < 6 or getattr(ring, 'burden', 0) < 3):
                ring.tapped = True
                ring.burden = getattr(ring, 'burden', 0) + 1
                for _ in range(ring.burden):
                    self.draw('The One Ring')
        for outlet in self.permanents_named('Carrion Feeder') + self.permanents_named('Bartolomé del Presidio'):
            victims = [u for u in self.units(0) if u is not outlet and u.token and
                       u.uid not in self.attacking and u.tough <= 1]
            if victims and self.has_card('Venerated Stormsinger'):
                self.sacrifice(outlet, min(victims, key=self.value))

    def land_play(self, key, **kwargs):
        result = super().land_play(key, **kwargs)
        if result and not kwargs.get('fetched'):
            self.foreign_land_played = True
            if key in self.foreign_keys:
                self.zones.move(key, 'battlefield')
        from .review_mana import FETCH
        if result and (key.rsplit('#', 1)[0] not in FETCH or kwargs.get('fetched')):
            for card, zone in list(self.zones.locations.items()):
                if zone == 'graveyard' and card in self.cards and self.cards[card]['name'] == 'Bloodghast':
                    with self.event_batch():
                        self.push('Bloodghast landfall', lambda k=card: self.return_card(k)
                                  if self.zones.locations.get(k) == 'graveyard' else None)
        return result

    def after_attackers(self, i, attacks):
        with self.event_batch():
            declared = list(attacks)
            super().after_attackers(i, attacks)
            if i == 0 and declared:
                self.refresh_board()
                for source in self.permanents_named('Battle Angels of Tyr'):
                    defender = next((j for u, j in declared if u is source), None)
                    if defender is not None:
                        def myriad(s=source, d=defender):
                            for seat in self.live():
                                if seat in (0, d):
                                    continue
                                for copy in self.copy_token(s, attacking=seat):
                                    self.delayed_exile.add(copy.uid)
                                    attacks.append((copy, seat))
                        self.queue_ability(source, 'Battle Angels of Tyr myriad', myriad, attack=True)
                for source in self.permanents_named('Venerated Stormsinger'):
                    target = next((j for u, j in declared if u is source), None)
                    if target is not None:
                        self.queue_ability(source, 'Venerated Stormsinger mobilize',
                            lambda j=target: self.add_attack_tokens(
                                attacks, 'Warrior', 1, 1, ('red',), j,
                                delayed=True, types=('Warrior',)), attack=True)
                for source in self.permanents_named('Karlach, Fury of Avernus'):
                    if getattr(self, 'board_combat_index', 0) == 0:
                        def extra():
                            for u in self.units(0):
                                if u.uid in self.attacking:
                                    u.tapped = False
                                    self.grant_trait(u, 'first')
                            self.refresh_board()
                            self.extra_combats += 1
                        self.queue_ability(source, 'Karlach', extra, attack=True,
                                           caused_by_self=any(u is source for u, _ in declared))
                self.board_combat_index = getattr(self, 'board_combat_index', 0) + 1

    def after_damage_step(self, i, hits, step, snapshot):
        super().after_damage_step(i, hits, step, snapshot)
        if i != 0:
            return
        with self.event_batch():
            for source, seat, amount in hits:
                if amount > 0 and self.name(source) == 'Ragavan, Nimble Pilferer':
                    top = next((c for c in self.opponent_cards
                                if c.owner == seat and c.zone == 'library'), None)
                    self.opponent_hit_exile(source, seat, top)
                if amount <= 0 or self.name(source) != 'Battle Angels of Tyr':
                    continue
                for _ in range(self.trigger_count(source)):
                    def reward(j=seat):
                        others = [p for p in self.live() if p != j]
                        hand = lambda p: len(self.hand) if p == 0 else self.players[p].stock
                        lands = lambda p: len(self.lands()) if p == 0 else self.players[p].lands
                        if all(hand(j) > hand(p) for p in others):
                            self.draw('Battle Angels of Tyr')
                        if all(lands(j) > lands(p) for p in others):
                            self.treasure()
                        if all(self.players[j].life > self.players[p].life for p in others):
                            self.gain_life(3)
                    self.push('Battle Angels of Tyr damage', reward)

    def resolve_cast(self, key, name, face, mode, x, targets, squad, target):
        if name == 'Ragavan, Nimble Pilferer' and mode == 'dash':
            result = super().resolve_cast(key, name, face, mode, x, targets, squad, target)
            if result:
                unit = next((u for u in self.units(0) if self.ids.get(u.uid) == key), None)
                if unit:
                    self.grant_trait(unit, 'haste')
                    unit.dash_return = True
                    self.refresh_board()
            return result
        # A Diamond without a land never enters the battlefield.
        if name == 'Mox Diamond' and not any(self.cards[k]['kind'] == 'land' for k in self.hand):
            countered = self.counter_development(0, 'ramp')
            self.note('resolution', card=key, success=not countered)
            self.zones.move(key, 'graveyard')
            return not countered
        return super().resolve_cast(key, name, face, mode, x, targets, squad, target)

    def sideboard_cast_ring_entry(self, source):
        self.push('The One Ring protection',
                  lambda: setattr(self, 'ring_protected_until', self.players[0].turns + 1))

    def answer(self, i, kind, why):
        if i and getattr(self, 'ranger_lock', False) and kind in ('counter', 'remove', 'wipe'):
            return False
        selected = None
        if i and hasattr(self.players[i], 'response_pool'):
            previous = getattr(self, 'counter_window', '')
            self.counter_window = why if kind == 'counter' else ''
            try:
                selected = self.select_answer(i, kind, getattr(self, 'response_target', None)
                                              if kind == 'remove' else None)
            finally:
                self.counter_window = previous
        result = super().answer(i, kind, why)
        if result and i and kind == 'counter':
            self.last_counter_seat = i
            self.last_counter_name = selected['spell'].name if selected else None
        if result and i and selected:
            spell = selected['spell']
            target = getattr(self, 'response_target', None)
            respond = (kind == 'counter' and getattr(self, 'window_caster', None) == 0
                       or kind == 'remove' and target is not None
                       and self.owner(target) == 0 and self.value(target) >= 5)
            return self.named_opponent_action(i, spell, kind, respond=respond)
        return result

    def profile_wipe(self, i):
        previous = getattr(self, '_wipe_stopped', False)
        self._wipe_stopped = False
        try:
            return super().profile_wipe(i)
        finally:
            self._wipe_stopped = previous

    def answer_specific(self, i, c, kind, cost=None):
        if kind == 'wipe' and getattr(self, '_wipe_stopped', False):
            return False
        result = super().answer_specific(i, c, kind, cost)
        if result and i:
            own = sum(self.value(x) for x in self.units(0))
            resolved = self.named_opponent_action(i, c['spell'], kind,
                                                  respond=kind == 'wipe' and own >= 8)
            if kind == 'wipe' and not resolved:
                self._wipe_stopped = True
            return resolved
        return result

    def respond_to_abstract_counter(self, caster):
        """Offer a blast against the named counter selected by the Lab."""
        if caster != 0 or getattr(self, 'blast_response', False):
            return True
        seat = getattr(self, 'last_counter_seat', None)
        name = getattr(self, 'last_counter_name', None)
        if seat is None or name not in BLUE_COUNTERS:
            return True
        if not any(self.cards[k]['name'] in ('Pyroblast', 'Red Elemental Blast')
                   and self.mana_plan(self.card_cost(self.cards[k]['name'])) is not None
                   for k in self.hand):
            return True
        card = self.opponent_card(name, seat, colors=('U',),
                                  types=('Instant',), zone='hand')
        self.blast_response = True
        try:
            # True means the counter resolved. The explicit spell path handles
            # the blast's cost, targets, possible counter and zone changes.
            return self.cast_opponent_spell(card, lambda: None)
        finally:
            self.blast_response = False

    def counter_development(self, i, kind):
        previous = getattr(self, 'window_caster', None)
        self.window_caster = i
        try:
            countered = super().counter_development(i, kind)
        finally:
            self.window_caster = previous
        if countered and i == 0 and not getattr(self, 'blast_response', False):
            if not self.respond_to_abstract_counter(i):
                self.note('counter_overcome', player=i, kind=kind)
                return False
        return countered

    def intercept(self, i, why, targets):
        previous = getattr(self, 'window_caster', None)
        self.window_caster = i
        try:
            countered = super().intercept(i, why, targets)
        finally:
            self.window_caster = previous
        if countered and i == 0 and not getattr(self, 'blast_response', False):
            if not self.respond_to_abstract_counter(i):
                self.note('counter_overcome', player=i, kind=why)
                return False
        return countered

    def finish(self):
        if self.active == 0 and self.winner is None:
            with self.event_batch():
                for source in self.permanents_named('Braids, Arisen Nightmare'):
                    self.queue_ability(source, 'Braids, Arisen Nightmare',
                                       lambda: self.arisen_braids())
            self.resolve_pending()
        if self.winner is None and self.players[0].alive:
            for key in list(self.hand):
                if self.cards[key]['name'] != 'Archivist of Oghma':
                    continue
                cost = self.card_cost('Archivist of Oghma')
                if self.mana_plan(cost) is not None and self.preserves_response(cost):
                    previous = getattr(self, 'phase', None)
                    self.phase = 'end'
                    try:
                        self.cast_action(key)
                    finally:
                        self.phase = previous
        for unit in list(self.units(0)):
            if getattr(unit, 'dash_return', False):
                key = self.ids.get(unit.uid)
                if key and self.remove(unit, 'bounce', 'dash', 0):
                    if key not in self.hand:
                        self.hand.append(key)
        result = super().finish()
        self.board_hexproof = False
        self.board_life_lock = False
        self.ranger_lock = False
        self.red_noncombat = 0
        self.expire_opponent_permissions()
        return result

    def permanent_types(self, piece):
        types = set(getattr(piece, 'card_types', ()))
        name = self.name(piece)
        line = self.carddata.get(name, {}).get('type_line', '').split(' — ')[0]
        types.update(t.lower() for t in ('Artifact', 'Creature', 'Enchantment',
                                        'Land', 'Planeswalker') if t in line)
        if piece.kind == 'land':
            types.add('land')
        if piece.kind == 'unit':
            types.add('creature')
        return types

    def arisen_braids(self):
        allowed = {'artifact', 'creature', 'enchantment', 'land', 'planeswalker'}
        options = [p for p in self.pieces(0) if self.permanent_types(p) & allowed
                   and self.name(p) != 'Braids, Arisen Nightmare']
        # Prefer expendable tokens; avoid giving up mana or a valuable engine.
        def cost(p):
            types = self.permanent_types(p)
            if p.token:
                return 0 if 'creature' not in types else 1
            if 'land' in types:
                return 8 if len(self.lands()) <= 5 else 4
            return max(2, self.value(p))
        if not options:
            return
        victim = min(options, key=cost)
        if cost(victim) > 4:
            self.note('arisen_braids_decline')
            return
        types = self.permanent_types(victim) & allowed
        if victim.kind == 'land':
            self.players[0].lands = max(0, self.players[0].lands - 1)
        if not self.remove(victim, 'sacrifice', 'Braids, Arisen Nightmare', 0):
            return
        self.sync_mana()
        self.note('arisen_braids_sacrifice', types=sorted(types))
        for seat in list(self.live()):
            if seat == 0:
                continue
            choices = [p for p in self.pieces(seat) if self.permanent_types(p) & types]
            # Opponents give up low-value permanents when available.
            cheapest = min(choices, key=self.value) if choices else None
            if cheapest is not None:
                self.remove(cheapest, 'sacrifice', 'Braids, Arisen Nightmare', seat)
                self.note('arisen_braids_opponent_sacrifice', player=seat)
            elif 'land' in types and self.players[seat].lands:
                self.players[seat].lands -= 1
                self.note('arisen_braids_opponent_sacrifice', player=seat)
            else:
                self.change_life(seat, -2)
                self.draw('Braids, Arisen Nightmare')
                self.note('arisen_braids_payoff', player=seat)

    def activate_utility(self):
        self.activate_sideboard_artifacts()
        for source in self.permanents_named('Dauthi Voidwalker'):
            choices = [c for c in self.opponent_cards if c.zone == 'exile' and c.void
                       and c.name in self.carddata]
            if choices and self.ready(source) and self.active == 0 and self.phase == 'main':
                choice = max(choices, key=lambda c: self.carddata[c.name].get('cmc', 0))
                self.activate_voidwalker(source, choice)
        for boots in self.permanents_named('Swiftfoot Boots'):
            options = [u for u in self.units(0) if u.uid != boots.attached_to and 'shroud' not in u.traits]
            if not options:
                continue
            target = max(options, key=lambda u: (u.commander, self.value(u)))
            current = next((u for u in self.units(0) if u.uid == boots.attached_to), None)
            if current and (current.commander, self.value(current)) >= (target.commander, self.value(target)):
                continue
            if self.pay_mana('{1}', why='Swiftfoot Boots equip'):
                boots.attached_to = target.uid
                self.refresh_board()
                self.note('equip', gear=boots.uid, target=target.uid)
        for land in self.lands():
            if getattr(land, 'ojer_back', False) and getattr(self, 'red_noncombat', 0) >= 4:
                if self.mana_plan('{2}{R}') is not None and not land.tapped:
                    land.tapped = True
                    if self.pay_mana('{2}{R}', why='Temple of Power'):
                        face = self.face_data('Ojer Axonil, Deepest Might')
                        land.kind = 'unit'
                        land.card_types = {'creature'}
                        land.base_power, land.base_tough = int(face['power']), int(face['toughness'])
                        land.base_traits = self.face_traits(face)
                        land.subtypes = {'God'}
                        land.ojer_back = False
                        self.players[0].lands -= 1
                        self.refresh_board()
                    else:
                        land.tapped = False

    def protect_solphim(self, source):
        if len(self.hand) < 2 or 'indestructible' in source.traits:
            return False
        payment = next(((cost, life) for cost, life in (
            ('{1}{R}{R}', 0), ('{1}{R}', 2), ('{1}', 4))
            if self.mana_plan(cost) is not None and
            (not life or self.players[0].life > life + 3 and not self.life_locked())), None)
        if payment is None:
            return False
        cost, life = payment
        if not self.pay_mana(cost, why='Solphim'):
            return False
        self.change_life(0, -life)
        for _ in range(2):
            self.discard_from_hand(max(self.hand, key=lambda k: self.cards[k]['cost']), 'Solphim')
        source.base_traits += ('indestructible',)
        self.refresh_board()
        return True

    def play_gravecrawler_loop(self):
        """Use real casts and sacrifices for profitable, legal main-phase loops."""
        if self.active != 0 or self.phase not in ('main', 'post') or self.spell_stack:
            return
        payoffs = ('Blood Artist', 'Elas il-Kor, Sadistic Pilgrim', 'Mayhem Devil',
                   'Purphoros, God of the Forge', "Warleader's Call",
                   'General Kreat, the Boltbringer', 'Marionette Apprentice', 'Impact Tremors',
                   'Pitiless Plunderer')
        if not any(self.has_card(n) for n in payoffs):
            return
        # Treasure-only loops need a finite mana budget for the rest of the turn.
        combat_payoff = any(self.has_card(n) for n in payoffs if n != 'Pitiless Plunderer')
        budget = 128 if combat_payoff else 8
        for _ in range(budget):
            if self.winner is not None or not self.players[0].alive:
                return
            crawler = next((u for u in self.units(0) if self.name(u) == 'Gravecrawler'
                            and not u.token), None)
            if crawler is None or not any(
                    u is not crawler and 'Zombie' in getattr(u, 'subtypes', ())
                    for u in self.units(0)):
                return
            altar = next(iter(self.permanents_named('Phyrexian Altar')), None)
            plunder = self.has_card('Pitiless Plunderer')
            outlet = altar
            if outlet is None and plunder:
                outlet = next((u for n in ('Carrion Feeder', 'Viscera Seer',
                    'Goblin Bombardment', 'Bartolomé del Presidio')
                    for u in self.permanents_named(n) if u is not crawler), None)
            if outlet is None and not self.life_locked() and self.players[0].life > 1 and (
                    self.has_card('Blood Artist') or
                    self.has_card('Elas il-Kor, Sadistic Pilgrim')):
                outlet = next(iter(self.permanents_named('Warren Soultrader')), None)
            if outlet is None:
                return
            key = self.ids.get(crawler.uid)
            if not key or not self.sacrifice(outlet, crawler, color='B'):
                return
            if self.winner is not None or self.zones.locations.get(key) != 'graveyard':
                return
            if self.mana_plan('{B}') is None:
                return
            self.exiled_playable.append(key)
            try:
                if not self.cast_action(key):
                    return
            finally:
                self.exiled_playable[:] = [k for k in self.exiled_playable if k != key]
        self.note('gravecrawler_loop_budget', limit=budget)

    def play_main(self, allow_land=True):
        # Exile Simian Spirit Guide only when the additional red mana unlocks
        # a spell in hand. Gravecrawler is offered only while a Zombie is present.
        if any('Zombie' in getattr(u, 'subtypes', ()) for u in self.units(0)):
            for k, zone in list(self.zones.locations.items()):
                if zone == 'graveyard' and k in self.cards and self.cards[k]['name'] == 'Gravecrawler':
                    if k not in self.exiled_playable:
                        self.exiled_playable.append(k)
        for k in list(self.hand):
            if self.cards[k]['name'] != 'Simian Spirit Guide':
                continue
            for spell in self.hand + ([self.cmd] if self.zones.locations.get(self.cmd) == 'command'
                                      and not any(u.commander for u in self.units(0)) else []):
                if spell == k or self.cards[spell]['kind'] == 'land':
                    continue
                cost = self.card_cost(self.cards[spell]['name'])
                if self.mana_plan(cost) is not None:
                    continue
                self.floating.append('R')
                try:
                    possible = self.mana_plan(cost) is not None
                finally:
                    self.floating.pop()
                if possible:
                    self.hand.remove(k)
                    self.zones.move(k, 'exile')
                    self.floating.append('R')
                    self.sync_mana()
                    self.note('mana_ability', source='Simian Spirit Guide')
                    break
        result = super().play_main(allow_land)
        self.play_gravecrawler_loop()
        self.play_citadel_top()
        for card in list(self.opponent_cast_permissions):
            if card.zone == 'exile':
                self.play_opponent_exile(card)
        self.exiled_playable[:] = [k for k in self.exiled_playable
            if self.zones.locations.get(k) != 'graveyard']
        return result


    def commander_wanted(self, i, cost):
        if i and self.has_card('Mayor Tong of Chin Village'):
            return False
        return super().commander_wanted(i, cost)

    def sideboard_braids(self, seat):
        if seat not in self.live():
            return
        candidates = [u for u in self.pieces(seat)
                      if {'artifact', 'creature', 'land'} & u.card_types
                      or u.kind == 'unit']
        if seat == 0:
            if not candidates:
                return
            victim = min(candidates, key=lambda u: (
                not u.token, self.value(u), self.name(u) == 'Braids, Cabal Minion'))
            if victim.kind == 'land':
                self.players[0].lands = max(0, self.players[0].lands - 1)
            self.remove(victim, 'sacrifice', 'Braids, Cabal Minion', seat)
            self.sync_mana()
        elif candidates:
            victim = min(candidates, key=self.value)
            self.remove(victim, 'sacrifice', 'Braids, Cabal Minion', seat)
        elif self.players[seat].lands:
            self.players[seat].lands -= 1
            self.players[seat].mana = min(self.players[seat].mana,
                self.players[seat].lands + self.players[seat].rocks)
            self.note('sacrifice_land', player=seat, source='Braids, Cabal Minion')

    def activate_citadel(self):
        for source in self.permanents_named("Bolas's Citadel"):
            options = [u for u in self.pieces(0) if u.kind != 'land' and 'land' not in u.card_types]
            if source.tapped or len(options) < 10:
                continue
            if not any(self.players[i].life <= 10 for i in self.live() if i != 0):
                continue
            victims = sorted(options, key=lambda u: (u is source, not u.token, self.value(u)))[:10]
            source.tapped = True
            with self.event_batch():
                self.remove_many([(u, 'sacrifice', "Bolas's Citadel", 0) for u in victims])
                self.push("Bolas's Citadel", lambda: self.hit_all(10))

    def note(self, event, **kw):
        result = super().note(event, **kw)
        # Lab records explicit draw actions as resource draws. Ordinary
        # per-turn income is excluded from Bowmasters' trigger.
        if event == 'draw_resources' and kw.get('player') != 0 and hasattr(self, 'ids'):
            with self.event_batch():
                for source in self.permanents_named('Orcish Bowmasters'):
                    for _ in range(kw.get('amount', 1) * self.trigger_count(source)):
                        self.push('Orcish Bowmasters', lambda s=source: self.bowmasters_ping(s))
        return result

    def play_citadel_top(self):
        for _ in range(20):
            if not self.has_card("Bolas's Citadel") or not self.library or self.winner is not None:
                return
            k = self.library[-1]
            name = self.cards[k]['name']
            if self.cards[k]['kind'] == 'land':
                used = any(e['event'] == 'land' and e.get('active') == 0 and
                           e.get('round') == self.round for e in self.log)
                if used or not self.land_play(k):
                    return
                self.library.pop()
                self.zones.move(k, 'battlefield')
                continue
            if name in RESPONSES or not self.allow_main_cast(name):
                return
            if name in SPELLS and not self.choose_spell_target(name):
                return
            if self.life_locked() or self.players[0].life <= self.cards[k]['cost'] + 3:
                return
            self.library.pop()
            self.exiled_playable.append(k)
            self.citadel_casting = True
            try:
                success = self.cast_action(k)
            finally:
                self.citadel_casting = False
            if not success and self.zones.locations.get(k) == 'library':
                self.exiled_playable.remove(k)
                self.library.append(k)
                return
            self.exiled_playable[:] = [q for q in self.exiled_playable if q != k]
        raise RuntimeError('Citadel sequence exceeded diagnostic limit')



class SideboardB3(SideboardRules, FullB3):
    pass


class SideboardB4(SideboardRules, FullB4):
    pass

