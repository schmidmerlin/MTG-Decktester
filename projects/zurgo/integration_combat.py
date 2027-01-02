"""Attack triggers, combat copies and additional combats for Zurgo."""

AJANI = 'Ajani, Nacatl Pariah // Ajani, Nacatl Avenger'
SEPH = 'Sephiroth, Fabled SOLDIER // Sephiroth, One-Winged Angel'
ROOM = "Dollmaker's Shop // Porcelain Gallery"


class CombatRules:
    def attack_bonus(self, i, attacker, defender, damage, assigned, blocks):
        bonus = super().attack_bonus(i, attacker, defender, damage, assigned, blocks)
        if i != 0 or not self.has_card('Professional Face-Breaker') or damage <= 0:
            return bonus
        if not any(self.projection(x, blocks.get(x.uid, [])) > 0 for x in assigned):
            bonus += 5
        return bonus

    def token_attack_projection(self, defender, attackers):
        """Estimate player damage after the defender assigns available blockers."""
        if self.damage_prevented(defender):
            return 0
        blockers = [b for b in self.units(defender) if not b.tapped]
        damage = 0
        for a in sorted(attackers, key=lambda u: u.power, reverse=True):
            legal = [b for b in blockers if self.can_block(a, b)]
            needed = 2 if 'menace' in a.traits else 1
            chosen = []
            if len(legal) >= needed:
                chosen = sorted(legal, key=lambda b: (-b.power, -b.tough))[:needed]
                blockers = [b for b in blockers if b not in chosen]
            damage += self.projection(a, chosen)
        return damage

    def token_attack_defender(self, attacks, label, power, tough, colors, defender, types, traits):
        from types import SimpleNamespace
        probe = SimpleNamespace(uid=-1, kind='unit', power=power, tough=tough, damage=0,
                                traits=tuple(traits) + tuple(colors), subtypes=set(types),
                                card_types={'creature'}, token=True)
        foes = [j for j in self.live() if j != 0]
        if not foes:
            return defender
        face = self.has_card('Professional Face-Breaker')
        def score(j):
            group = [a for a, d in attacks if d == j and self.owner(a) == 0]
            before = self.token_attack_projection(j, group)
            after = self.token_attack_projection(j, group + [probe])
            new_hit = int(before == 0 and after > 0)
            return (5 * new_hit * face + after - before,
                    new_hit, -len(group), j == defender, -j)
        return max(foes, key=score)

    def add_attack_tokens(self, attacks, label, power, tough, colors, defender,
                          count=1, delayed=False, types=(), traits=(), free_target=False):
        for _ in range(count):
            target = (self.token_attack_defender(attacks, label, power, tough, colors,
                       defender, types, traits) if delayed or free_target else defender)
            for x in self.token(label, power, tough, colors, attacking=target,
                                delayed=delayed, types=types, traits=traits):
                attacks.append((x, target))

    def after_attackers(self, i, attacks):
        # The fixture pilot has its own Mobilize hook. All attack triggers
        # for this path are handled here, including the commander's.
        if i != 0:
            return
        declared = list(attacks)
        self.attacking.update({x.uid: j for x, j in declared})
        living = [j for j in self.live() if j != 0]
        if not declared:
            return
        with self.event_batch():
            for attacker, _ in declared:
                if 'firebending' in getattr(attacker, 'subtypes', ()):
                    self.queue_ability(attacker, 'Firebending 1',
                                       lambda: self.floating.append('R'), attack=True)
            # Triggers are popped last-in-first-out. Resolve token makers
            # before Redoubled so it sees their tokens. If Caesar has no
            # sacrifice yet, resolve other token makers before Caesar too.
            caesar = "Caesar, Legion's Emperor"
            def stack_order(x):
                name = self.name(x)
                if name == 'Redoubled Stormsinger':
                    return 0
                if name == caesar and not any(u is not x for u in self.units(0)):
                    return 1
                if name == caesar:
                    return 3
                return 2
            for source in sorted(self.players[0].board, key=stack_order):
                if source.phased:
                    continue
                name = self.name(source)
                own = next((j for x, j in declared if x is source), None)
                trigger = (
                    own is not None and name in (
                        'Zurgo Stormrender', 'Stadium Headliner', 'Voice of Victory',
                        'Arabella, Abandoned Doll', 'Myrel, Shield of Argive',
                        'Aurelia, the Warleader', 'Hammers of Moradin',
                        'Hero of Bladehold', 'Mardu Siegebreaker',
                        'Redoubled Stormsinger', SEPH)
                    or name in ('Adeline, Resplendent Cathar', "Caesar, Legion's Emperor", ROOM,
                                'Endless Foot Assault')
                    or name == 'Ainok Strike Leader' and any(x is source or x.commander for x, _ in declared)
                    or name == 'Anim Pakal, Thousandth Moon' and any(
                        'Gnome' not in getattr(x, 'subtypes', ()) for x, _ in declared)
                    or name == 'General Kreat, the Boltbringer' and any(
                        'Goblin' in getattr(x, 'subtypes', ()) for x, _ in declared)
                )
                if name == 'Aurelia, the Warleader' and own is not None:
                    if source.uid in self.aurelia_used:
                        trigger = False
                    else:
                        self.aurelia_used.add(source.uid)
                if name == 'Hero of Bladehold' and own is not None:
                    def battle_cry(s=source):
                        for u in self.units(0):
                            if u.uid in self.attacking and u is not s:
                                self.temp_power[u.uid] = self.temp_power.get(u.uid, 0) + 1
                        self.refresh_board()
                    self.queue_ability(source, 'Battle cry', battle_cry, attack=True)
                if trigger:
                    def effect(s=source, n=name, defender=own):
                        self.resolve_attack(s, n, defender, declared, living, attacks)
                    self.queue_ability(source, name, effect, attack=True,
                                       caused_by_self=own is not None)

    def resolve_attack(self, source, name, defender, declared, living, attacks):
        living = [j for j in living if j in self.live()]
        first = defender if defender in living else (living[0] if living else None)
        if first is None:
            return
        if name in ('Zurgo Stormrender', 'Stadium Headliner', 'Voice of Victory'):
            self.add_attack_tokens(attacks, 'Warrior', 1, 1, ('red',), first,
                                   2 if name == 'Voice of Victory' else 1,
                                   delayed=True, types=('Warrior',))
        elif name == 'Adeline, Resplendent Cathar':
            for j in living:
                self.add_attack_tokens(attacks, 'Human', 1, 1, ('white',), j, types=('Human',))
        elif name == 'Ainok Strike Leader':
            for j in living:
                self.add_attack_tokens(attacks, 'Goblin', 1, 1, ('red',), j, types=('Goblin',))
        elif name == 'Anim Pakal, Thousandth Moon':
            source.plus_counters = getattr(source, 'plus_counters', 0) + 1
            self.refresh_board()
            self.add_attack_tokens(attacks, 'Gnome', 1, 1, (), first,
                                   source.plus_counters, types=('Gnome', 'Artifact'), free_target=True)
        elif name == 'General Kreat, the Boltbringer':
            self.add_attack_tokens(attacks, 'Goblin', 1, 1, ('red',), first, types=('Goblin',), free_target=True)
        elif name == 'Myrel, Shield of Argive':
            count = sum('Soldier' in getattr(x, 'subtypes', ()) for x in self.units(0))
            if count:
                self.token('Soldier', 1, 1, types=('Soldier', 'Artifact'), amount=count)
        elif name == 'Arabella, Abandoned Doll':
            amount = sum(x.power <= 2 for x in self.units(0))
            self.hit_all(amount, damage=True, source=source)
            self.gain_life(amount)
        elif name == 'Aurelia, the Warleader':
            for x in self.units(0):
                x.tapped = False
            self.extra_combats += 1
        elif name == 'Hero of Bladehold':
            # Battle cry and the Soldier ability are separate triggers.
            self.add_attack_tokens(attacks, 'Soldier', 1, 1, ('white',), first, 2,
                                   types=('Soldier',))
        elif name == 'Hammers of Moradin':
            for j in living:
                if j != first:
                    for x in self.copy_token(source, attacking=j):
                        self.delayed_exile.add(x.uid)
                        attacks.append((x, j))
            for j in living:
                options = [x for x in self.units(j) if self.legal(x, 'exile', 0)]
                if options:
                    max(options, key=lambda x: x.power).tapped = True
        elif name == 'Mardu Siegebreaker':
            key = self.exiled_links.get(source.uid)
            if key and self.zones.valid(self.exile_link_refs[source.uid], 'exile'):
                original = self.exile_snapshots[key]
                for j in living:
                    for x in self.copy_token(original, attacking=j, delayed=True):
                        attacks.append((x, j))
        elif name == 'Redoubled Stormsinger':
            tokens = [x for x in self.entered_tokens if x.kind == 'unit' and self.owner(x) == 0]
            for original in tokens:
                target = self.token_attack_defender(attacks, self.name(original), original.power,
                    original.tough, (), first, getattr(original, 'subtypes', ()), original.traits)
                for x in self.copy_token(original, attacking=target, delayed=True):
                    attacks.append((x, target))
        elif name == "Caesar, Legion's Emperor":
            victims = self.sacrifice_choices(source)
            if not victims or self.sacrifice_cost_score(victims[0]) > 6:
                return
            if not self.sacrifice_for_cost(victims[0], name):
                return
            # Choose two distinct modes. The damage mode resolves after the
            # token mode, so count creature tokens after creating the Soldiers.
            tokens = sum(x.token and x.kind == 'unit' for x in self.units(0))
            foes = [j for j in self.live() if j != 0]
            damage_amount = getattr(self, 'noncombat_amount', lambda s, j, n: n)
            lethal = any(not self.damage_prevented(j) and
                         damage_amount(source, j, tokens + 2) >= self.players[j].life
                         for j in foes)
            damage_mode = bool(foes) and (lethal or tokens + 2 >= 3)
            self.add_attack_tokens(attacks, 'Soldier', 1, 1, ('red', 'white'), first, 2,
                                   types=('Soldier',), traits=('haste',), free_target=True)
            if damage_mode:
                amount = sum(x.token and x.kind == 'unit' for x in self.units(0))
                target = min(foes, key=lambda j: (
                    self.damage_prevented(j),
                    self.players[j].life - damage_amount(source, j, amount)))
                if not self.damage_prevented(target):
                    dealt = damage_amount(source, target, amount)
                    if hasattr(self, 'record_red_damage'):
                        self.record_red_damage(source, dealt)
                    self.change_life(target, -dealt)
            else:
                self.draw(name)
                self.change_life(0, -1)
        elif name == ROOM:
            if 'shop' in getattr(source, 'doors', set()):
                for _ in {j for x, j in declared if 'Toy' not in getattr(x, 'subtypes', ())}:
                    self.token('Toy', 1, 1, ('white',), types=('Toy', 'Artifact'))
        elif name == 'Endless Foot Assault':
            for j in living:
                self.add_attack_tokens(attacks, 'Ninja', 1, 1, ('black',), j, types=('Ninja',))
        elif name == SEPH:
            if getattr(source, 'face', 0):
                victims = [x for x in self.sacrifice_choices(source)
                           if self.sacrifice_cost_score(x) <= 4]
                with self.event_batch():
                    sacrificed = sum(self.sacrifice_for_cost(x, name) for x in victims)
                    for _ in range(sacrificed):
                        self.draw(name)
            else:
                self.seph_sacrifice(source)

    def combat(self, i):
        def phase():
            try:
                return super(CombatRules, self).combat(i)
            finally:
                if i == 0:
                    self.attacking.clear()
        result = phase()
        if i == 0:
            while self.extra_combats and self.winner is None and self.players[0].alive:
                self.extra_combats -= 1
                self.floating.clear()
                self.sync_mana()
                self.note('additional_combat')
                result = phase()
        return result

    def end_combat(self):
        super().end_combat()
        for x in list(self.units(0)):
            if x.uid in self.delayed_exile:
                self.delayed_exile.remove(x.uid)
                self.remove(x, 'exile', 'myriad_end_combat', 0)
