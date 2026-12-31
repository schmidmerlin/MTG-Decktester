"""Spell costs, targets and response windows for the Zurgo Lab pilot."""
from itertools import combinations
import re
from .integration_cards import FELL, MALAKIR
from .integration_combat import ROOM

REMOVAL = {'Swords to Plowshares', 'Path to Exile', 'Anguished Unmaking',
           'Dire Tactics', 'Despark', FELL}
RESPONSES = {'Boros Charm', 'Flawless Maneuver', 'Clever Concealment',
             'Teferi\'s Protection', 'Deflecting Swat', 'Untimely Malfunction', MALAKIR}
SPELLS = REMOVAL | RESPONSES | {'Grand Crescendo', "Akroma's Will"}


class SpellRules:
    def spell_candidates(self, name):
        if name == MALAKIR:
            return [x for x in self.units(0) if self.legal(x, 'exile', 0)]
        if name not in REMOVAL:
            return []
        mode = 'destroy' if name == FELL else 'exile'
        candidates = []
        for x in self.pieces():
            if self.owner(x) == 0 or not self.legal(x, mode, 0):
                continue
            if name in ('Swords to Plowshares', 'Path to Exile', 'Dire Tactics') and x.kind != 'unit':
                continue
            if name == FELL and x.kind not in ('unit', 'walker'):
                continue
            if name == 'Despark' and (x.kind == 'land' or getattr(x, 'mana_value', 0) < 4):
                continue
            if name == 'Anguished Unmaking' and x.kind == 'land':
                continue
            candidates.append(x)
        return candidates

    def choose_spell_target(self, name):
        if name == "Akroma's Will":
            return True  # Neither mode targets.
        choices = self.spell_candidates(name)
        if not choices:
            return None
        if name == MALAKIR:
            return max(choices, key=self.value)
        return self.choose_target(0, choices)

    def can_convoke(self, cost):
        # At most four creatures can pay for Clever Concealment.
        units = sorted((x for x in self.units(0) if not x.tapped),
                       key=lambda x: ('white' not in x.traits, self.value(x)))[:12]
        symbols = re.findall(r'\{([^}]+)\}', cost)
        total = sum(int(s) if s.isdigit() else 1 for s in symbols)
        for count in range(min(total, len(units)) + 1):
            for group in combinations(units, count):
                remaining = list(symbols)
                for x in group:
                    if 'white' in x.traits and 'W' in remaining:
                        remaining.remove('W')
                    else:
                        generic = next((i for i, s in enumerate(remaining) if s.isdigit()), None)
                        if generic is None:
                            break
                        value = int(remaining[generic]) - 1
                        if value:
                            remaining[generic] = str(value)
                        else:
                            remaining.pop(generic)
                else:
                    for x in group:
                        x.tapped = True
                    rest = ''.join('{' + s + '}' for s in remaining)
                    plan = self.mana_plan(rest)
                    for x in group:
                        x.tapped = False
                    if plan is not None:
                        return group, rest
        return None

    def pay_spell(self, name, cost, why, x=0):
        if name in ('Flawless Maneuver', 'Deflecting Swat') and any(u.commander for u in self.units(0)):
            cost = ''
        cost = cost.replace('{X}', '{%d}' % x)
        if name == 'Clever Concealment':
            plan = self.can_convoke(cost)
            if plan is None:
                return False
            group, cost = plan
            for u in group:
                u.tapped = True
            self.sync_mana()
            if not self.pay_mana(cost, why=why):
                for u in group:
                    u.tapped = False
                self.sync_mana()
                return False
            self.note('convoke', creatures=[u.uid for u in group])
            return True
        return self.pay_mana(cost, why=why)

    def phase_piece(self, x):
        if x.phased:
            return
        attached = self.attachments(x)
        x.phased = True
        self.attacking.pop(x.uid, None)
        for gear in attached:
            gear.phased = True
        self.note('phase_out', id=x.uid)

    def resolve_spell(self, name, target=None, *, mode=None, x=0, targets=()):
        if name in ('Swords to Plowshares', 'Path to Exile', 'Anguished Unmaking', 'Dire Tactics'):
            self.resolve_removal(name, target)
        elif name in ('Despark', FELL):
            if target in self.spell_candidates(name):
                self.targeted(0, target, 'destroy' if name == FELL else 'exile')
        elif name == MALAKIR:
            if target in self.units(0) and self.legal(target, 'exile', 0):
                self.change_life(0, -2)
                target.rebirth = True
        elif name == 'Grand Crescendo':
            for _ in range(x):
                self.token('Citizen', 1, 1, ('green', 'white'), types=('Citizen',))
            for u in self.units(0):
                u.shield = 'indestructible'
        elif name == 'Flawless Maneuver' or name == 'Boros Charm' and mode == 'indestructible':
            for u in self.players[0].board:
                if not u.phased and (name == 'Boros Charm' or u.kind == 'unit'):
                    u.shield = 'indestructible'
        elif name == 'Boros Charm' and mode == 'double':
            if target in self.units():
                self.grant_trait(target, 'double')
                self.refresh_board()
        elif name == 'Boros Charm' and mode == 'damage':
            if isinstance(target, int) and target in self.live() and target != 0:
                self.change_life(target, -4)
            elif target and self.owner(target) is not None and target.kind == 'walker':
                target.loyalty = getattr(target, 'loyalty', 4) - 4
                if target.loyalty <= 0:
                    self.remove(target, 'die', 'Boros Charm', 0)
        elif name == "Akroma's Will":
            if mode not in ('combat', 'protection', 'both'):
                raise ValueError('Invalid Akroma mode')
            for u in self.units(0):
                traits = []
                if mode in ('combat', 'both'):
                    traits.extend(('flying', 'vigilance', 'double'))
                if mode in ('protection', 'both'):
                    traits.extend(('lifelink', 'indestructible', 'protection_colors'))
                for trait in traits:
                    self.grant_trait(u, trait)
            self.refresh_board()
        elif name == 'Clever Concealment':
            for u in targets:
                if self.owner(u) == 0 and u.kind != 'land' and self.legal(u, 'exile', 0):
                    self.phase_piece(u)
        elif name == 'Teferi\'s Protection':
            self.life_lock_until = self.players[0].turns + 1
            for u in list(self.players[0].board):
                self.phase_piece(u)
        elif name == 'Untimely Malfunction' and mode == 'destroy':
            if target and 'artifact' in target.card_types:
                self.targeted(0, target, 'destroy')
        elif name == 'Untimely Malfunction' and mode == 'unblock':
            for u in targets[:2]:
                if u.kind == 'unit' and self.legal(u, 'exile', 0):
                    u.cant_block = True
        elif name in ('Deflecting Swat', 'Untimely Malfunction'):
            pass  # The incoming targeted effect is redirected by intercept.
        else:
            raise ValueError('Unimplemented spell mode: ' + name + '/' + str(mode))

    def legal_target_list(self, name, mode, targets):
        """Validate choices before paying costs. Recheck each on resolution."""
        if len({u.uid for u in targets}) != len(targets):
            return False
        if name == 'Clever Concealment':
            return all(self.owner(u) == 0 and u.kind != 'land' and
                       self.legal(u, 'exile', 0) for u in targets)
        if name == 'Untimely Malfunction' and mode == 'unblock':
            return 1 <= len(targets) <= 2 and all(
                u.kind == 'unit' and self.legal(u, 'exile', 0) for u in targets)
        return True

    def cast_action(self, key, *, target=None, mode=None, x=0, targets=(), face=0, squad=None):
        name = self.cards[key]['name']
        targets = tuple(targets)
        if name == "Akroma's Will":
            commander = any(u.commander for u in self.units(0))
            mode = mode or ('both' if commander else 'combat')
            if mode not in ('combat', 'protection', 'both') or (mode == 'both' and not commander):
                return False
        if not self.legal_target_list(name, mode, targets):
            return False
        if key != self.cmd and key not in self.hand and key not in self.exiled_playable:
            return False
        if key == self.cmd and (self.zones.locations.get(key) != 'command'
                                or any(u.commander for u in self.units(0))):
            return False
        if name in REMOVAL or name == MALAKIR:
            target = target or self.choose_spell_target(name)
            if target is None:
                return False
        cost = self.card_cost(name, face)
        if name == 'Endless Foot Assault':
            if squad is None:
                squad = next((n for n in (2, 1) if self.mana_plan(cost + '{1}{W}' * n)), 0)
            if squad < 0:
                raise ValueError('Negative squad payment')
            cost += '{1}{W}' * squad
        tax = 2 * self.players[0].cmd_casts if key == self.cmd else 0
        if tax:
            cost += '{%d}' % tax
        if not self.pay_spell(name, cost, 'cast:' + name, x=x):
            return False
        if key == self.cmd:
            self.players[0].cmd_casts += 1
        elif key in self.hand:
            self.hand.remove(key)
        else:
            self.exiled_playable.remove(key)
        face_data = self.face_data(name, face)
        if 'Creature' not in face_data['type_line']:
            self.cast_noncreature.add(0)
        self.zones.move(key, 'stack')
        self.note('cast', card=key, cost=cost, tax=tax, mode=mode, x=x)
        with self.stack_frame(name, 0, target):
            return self.resolve_cast(key, name, face, mode, x, targets, squad, target)

    def resolve_cast(self, key, name, face, mode, x, targets, squad, target):
        typ = self.face_data(name, face)['type_line']
        kind = ('commander' if key == self.cmd else 'unit' if 'Creature' in typ else
                'ramp' if name in ('Sol Ring', 'Arcane Signet', 'Talisman of Conviction',
                                   'Talisman of Hierarchy') else
                'spell' if name in SPELLS else 'engine')
        countered = self.counter_development(0, kind)
        self.note('resolution', card=key, success=not countered)
        if countered:
            self.zones.move(key, 'command' if key == self.cmd else 'graveyard')
            return False
        with self.event_batch():
            if name in SPELLS:
                self.resolve_spell(name, target, mode=mode, x=x, targets=targets)
            else:
                self.cast_face = face
                permanent = self.create_card(key)
                if name == 'Windcrag Siege':
                    if mode not in (None, 'Mardu', 'Jeskai'):
                        raise ValueError('Invalid Windcrag Siege mode')
                    permanent.mode = mode or 'Mardu'
                if name == 'Endless Foot Assault':
                    for _ in range(squad or 0):
                        self.copy_token(permanent)
                if name == ROOM:
                    permanent.doors = {'gallery' if face else 'shop'}
                self.cast_face = 0
                self.legend_rule()
        if name in SPELLS:
            self.zones.move(key, 'graveyard')
        self.check()
        return True

    def try_protection(self, targets, mode):
        threatened = [u for u in targets if self.owner(u) == 0 and not u.phased]
        if not threatened or sum(self.value(u) for u in threatened) < 4:
            return False
        if mode == 'destroy' and any(u.token for u in threatened):
            for leader in self.permanents_named('Ainok Strike Leader'):
                if self.sacrifice(leader, leader):
                    return True
        in_hand = {self.cards[k]['name']: k for k in self.hand}
        options = []
        if mode == 'destroy':
            for name in ('Flawless Maneuver', 'Boros Charm', 'Grand Crescendo', "Akroma's Will"):
                if name in in_hand and any(u.kind == 'unit' for u in threatened):
                    options.append((name, 'protection' if name == "Akroma's Will" else 'indestructible', ()))
        if 'Clever Concealment' in in_hand:
            eligible = tuple(u for u in threatened if u.kind != 'land' and 'shroud' not in u.traits)
            if eligible:
                options.append(('Clever Concealment', 'phase', eligible))
        if 'Teferi\'s Protection' in in_hand:
            options.append(("Teferi's Protection", 'phase', ()))
        for name, choice, group in options:
            if self.cast_action(in_hand[name], mode=choice, x=0, targets=group):
                return True
        return False

    def before_combat(self, i):
        parent = getattr(super(), 'before_combat', None)
        if parent:
            parent(i)
        if i == 0 or not self.players[i].alive:
            return
        threats = [x for x in self.units(i) if x.commander or x.power >= 6]
        if not threats:
            return
        target = max(threats, key=self.value)
        if not target.commander and target.power < self.players[0].life:
            return
        self.respond_remove(0, target, 'before_combat')

    def tactical_finish(self):
        for key in list(self.hand):
            name = self.cards[key]['name']
            if name == 'Boros Charm':
                lethal = [i for i in self.live() if i != 0 and self.players[i].life <= 4]
                if lethal:
                    self.cast_action(key, mode='damage', target=min(lethal, key=lambda i: self.players[i].life))
            elif name == 'Untimely Malfunction':
                artifacts = [u for u in self.pieces() if self.owner(u) != 0
                             and 'artifact' in u.card_types and self.legal(u, 'destroy', 0)
                             and self.value(u) >= 6]
                if artifacts:
                    self.cast_action(key, mode='destroy', target=self.choose_target(0, artifacts))

    def before_blockers(self, i, attacks):
        parent = getattr(super(), 'before_blockers', None)
        if parent:
            parent(i, attacks)
        if i != 0:
            return
        key = next((k for k in self.hand if self.cards[k]['name'] == 'Untimely Malfunction'), None)
        if not key or not attacks:
            return
        # Only creatures controlled by the attacked players can block.
        attackers = [(a, j) for a, j in attacks if self.owner(a) == 0]
        options = []
        for b in self.units():
            if b.tapped or not self.legal(b, 'exile', 0):
                continue
            matched = [a for a, j in attackers if self.owner(b) == j and self.can_block(a, b)]
            if matched:
                score = max(a.power + (5 if a.commander else 0) for a in matched)
                options.append((score, b))
        options.sort(key=lambda pair: (pair[0], self.value(pair[1])), reverse=True)
        if options:
            self.cast_action(key, mode='unblock', targets=[b for _, b in options[:2]])


    def after_blocks(self, i, attacks, blocks):
        parent = getattr(super(), 'after_blocks', None)
        if parent:
            parent(i, attacks, blocks)
        if i == 0:
            key = next((k for k in self.hand if self.cards[k]['name'] == 'Boros Charm'), None)
            for a, j in attacks:
                if key and a.commander and not blocks.get(a.uid) and (
                        a.power * 2 >= self.players[j].life or
                        self.players[j].cmd_damage[a.uid] + a.power * 2 >= 21):
                    self.cast_action(key, mode='double', target=a)
                    break
        incoming = ([a for a, _ in attacks] if i != 0 else
                    [b for group in blocks.values() for b in group])
        if i == 0:
            self.activate_pumps()
        if incoming:
            for outlet in self.permanents_named("Martyr's Cause"):
                victims = [u for u in self.units(0) if u.token]
                if not victims:
                    break
                source = max(incoming, key=lambda u: u.power)
                if source.power < 3:
                    continue
                with self.event_batch():
                    self.sacrifice_for_cost(min(victims, key=self.value), "Martyr's Cause")
                    self.prevention.append(source.uid)
                    self.note('damage_shield', source=source.uid)
                break

    def intercept(self, i, why, targets):
        if i != 0 and why in ('wipe', 'removal'):
            mode = getattr(self, 'mode', 'destroy') if why == 'wipe' else getattr(self, 'incoming_mode', 'exile')
            if mode == 'destroy':
                rebirth = next((k for k in self.hand if self.cards[k]['name'] == MALAKIR), None)
                creature = next((u for u in targets if self.owner(u) == 0 and u.kind == 'unit'
                                 and not u.token and self.legal(u, 'exile', 0)), None)
                if rebirth and creature and self.value(creature) >= 5:
                    self.cast_action(rebirth, target=creature)
            self.protect_mondrak(targets, mode)
            if self.try_protection(targets, mode):
                self.note('protected', reason=why)
                if why == 'removal':
                    return True
                # A wipe still resolves against the remaining permanents.
            if why == 'removal' and len(targets) == 1:
                victim = targets[0]
                if self.owner(victim) == 0 and victim.token:
                    outlets = [u for u in self.players[0].board if not u.phased and
                               self.name(u) in ("Goblin Bombardment", "Ashnod's Altar",
                               'Phyrexian Altar', 'Viscera Seer', 'Warren Soultrader')]
                    for outlet in outlets:
                        if self.sacrifice(outlet, victim):
                            self.note('sacrifice_response', id=victim.uid)
                            return True
        return super().intercept(i, why, targets)

    def targeted(self, i, x, mode='exile'):
        self.incoming_mode = mode
        try:
            with self.stack_frame('targeted effect', i, x) as frame:
                if i != 0 and self.owner(x) == 0:
                    redirect = next((k for k in self.hand if self.cards[k]['name'] in
                                     ('Deflecting Swat', 'Untimely Malfunction')), None)
                    if redirect and (self.value(x) >= 5 or x.commander):
                        scope = self.removal_spec(i)[0]
                        if scope == 'unavailable':
                            scope = 'creature' if x.kind == 'unit' else 'any'
                        alternatives = [u for u in self.pieces() if self.owner(u) in self.live() and self.owner(u) != 0
                                        and (scope == 'any' or scope in u.card_types)
                                        and self.legal(u, mode, i)]
                        if alternatives:
                            new = self.choose_target(0, alternatives)
                        if alternatives and self.cast_action(redirect, mode='redirect'):
                            frame['target'] = new
                            self.note('redirect', old=x.uid, new=new.uid)
                            super().targeted(i, new, mode)
                            return False
                return super().targeted(i, x, mode)
        finally:
            self.incoming_mode = None
