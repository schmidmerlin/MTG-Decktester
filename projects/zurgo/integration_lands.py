"""Land play, channel, cycling and Arena of Glory on the Lab table."""
import re


class LandAbilities:
    def land_context(self, exclude=None):
        # Lab opponents have land counts and archetypes, not deck lists.
        # Model their available colours locally for Exotic Orchard only.
        palettes = {'aggro': 'WR', 'stompy': 'G', 'control_combo': 'UB',
                    'voltron': 'W', 'board': 'WBR', 'ramp': 'G',
                    'artifacts': 'U', 'graveyard': 'B', 'spells': 'UR',
                    'control': 'UW'}
        colors = set()
        for p in self.players[1:]:
            if p.alive:
                palette = palettes.get(p.archetype, '')
                colors.update(palette[:max(0, min(p.lands, len(palette)))])
        self.opponent_land_colors = colors
        return super().land_context(exclude)

    def land_play(self, key, **kwargs):
        result = super().land_play(key, **kwargs)
        name = key.rsplit('#', 1)[0]
        if result:
            self.zones.move(key, 'battlefield')
        if result and name == 'Shadowy Backstreet' and self.library:
            with self.event_batch():
                top = self.library[-1]
                if self.cards[top]['kind'] == 'land' and len(self.lands()) >= 5:
                    self.graveyard.append(self.library.pop())
                self.note('surveil', card='Shadowy Backstreet')
        return result

    def legendary_count(self):
        return sum('Legendary' in self.carddata.get(self.name(x), {}).get('type_line', '')
                   for x in self.units(0))

    def arena_plan(self, name, cost):
        if 'Creature' not in self.face_data(name).get('type_line', ''):
            return None
        for arena in self.permanents_named('Arena of Glory'):
            if arena.tapped or getattr(arena, 'exerted', False):
                continue
            arena.tapped = True
            payment = self.mana_plan('{R}')
            if payment is not None:
                sources, rest = payment
                saved = list(self.floating)
                for source, _ in sources:
                    source.tapped = True
                self.floating = rest + list('RR')
                possible = self.mana_plan(cost) is not None
                self.floating = saved
                for source, _ in sources:
                    source.tapped = False
                arena.tapped = False
                if possible:
                    return arena
            else:
                arena.tapped = False
        return None

    def pay_spell(self, name, cost, why, x=0):
        self.arena_haste = False
        actual = cost.replace('{X}', '{%d}' % x)
        if self.mana_plan(actual) is None or name == 'Zurgo Stormrender':
            arena = self.arena_plan(name, actual)
            if arena:
                arena.tapped = True
                if not self.pay_mana('{R}', why='exert:Arena of Glory'):
                    arena.tapped = False
                    return False
                arena.exerted = True
                self.floating.extend('RR')
                self.arena_haste = True
                self.sync_mana()
                self.note('exert', card='Arena of Glory')
        return super().pay_spell(name, cost, why, x)

    def cast_action(self, key, **kwargs):
        result = super().cast_action(key, **kwargs)
        if result and getattr(self, 'arena_haste', False):
            x = next((u for u in self.units(0) if self.ids.get(u.uid) == key), None)
            if x:
                self.grant_trait(x, 'haste')
                self.refresh_board()
        self.arena_haste = False
        return result

    def discard_from_hand(self, key, reason):
        if key not in self.hand:
            return False
        self.hand.remove(key)
        self.graveyard.append(key)
        self.note('discard', card=key, reason=reason)
        return True

    def channel_eiganjo(self, target, *, combat=False):
        key = next((k for k in self.hand if self.cards[k]['name'] == 'Eiganjo, Seat of the Empire'), None)
        if not key or not combat or target.kind != 'unit' or not self.legal(target, 'exile', 0):
            return False
        cost = '{%d}{W}' % max(0, 2 - self.legendary_count())
        if not self.pay_mana(cost, why='channel:Eiganjo'):
            return False
        self.discard_from_hand(key, 'Eiganjo channel')
        target.damage += 4
        if target.damage >= target.tough and 'indestructible' not in target.traits:
            self.remove(target, 'destroy', 'Eiganjo channel', 0)
        return True

    def land_hand_actions(self):
        for key in list(self.hand):
            name = self.cards[key]['name']
            if name == 'Sokenzan, Crucible of Defiance' and len(self.lands()) >= 5:
                cost = '{%d}{R}' % max(0, 3 - self.legendary_count())
                if self.pay_mana(cost, why='channel:Sokenzan'):
                    self.discard_from_hand(key, 'Sokenzan channel')
                    with self.event_batch():
                        for u in self.token('Spirit', 1, 1, types=('Spirit',), traits=('haste',)):
                            pass
                        for u in self.token('Spirit', 1, 1, types=('Spirit',), traits=('haste',)):
                            pass
            elif name == 'Savai Triome' and len(self.lands()) >= 5 and self.pay_mana('{3}', why='cycling'):
                self.discard_from_hand(key, 'cycling')
                self.draw('Savai Triome')

    def after_blocks(self, i, attacks, blocks):
        parent = getattr(super(), 'after_blocks', None)
        if parent:
            parent(i, attacks, blocks)
        enemies = ([x for group in blocks.values() for x in group] if i == 0
                   else [a for a, _ in attacks if self.owner(a) != 0])
        target = next((x for x in enemies if x.tough - x.damage <= 4
                       and self.value(x) >= 4 and 'indestructible' not in x.traits), None)
        if target:
            self.channel_eiganjo(target, combat=True)
