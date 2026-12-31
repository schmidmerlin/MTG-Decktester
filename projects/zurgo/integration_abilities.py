"""Activated abilities and combat-damage triggers used by the Zurgo pilot."""
from .integration_combat import AJANI, SEPH
from .integration_cards import ELSPETH, MARDU


class AbilityRules:
    def answer(self, i, kind, why):
        if i == 0 and why == 'combo':
            target = getattr(self, 'combo_context', None)
            return kind == 'remove' and target is not None and self.respond_remove(0, target, why)
        result = super().answer(i, kind, why)
        if result and i:
            self.opponent_noncreature(i)
        return result

    def removal_legal(self, i, x):
        if i:
            return super().removal_legal(i, x)
        from .integration_spells import REMOVAL
        return any(self.cards[k]['name'] in REMOVAL
                   and x in self.spell_candidates(self.cards[k]['name'])
                   and self.mana_plan(self.card_cost(self.cards[k]['name'])) is not None
                   for k in self.hand)

    def respond_remove(self, i, x, why):
        if i:
            return super().respond_remove(i, x, why)
        from .integration_spells import REMOVAL
        for k in list(self.hand):
            n = self.cards[k]['name']
            if n in REMOVAL and x in self.spell_candidates(n):
                return self.cast_action(k, target=x)
        return False

    def stop_combo(self, i):
        self.players[0].answers['remove'] = int(any(
            self.removal_legal(0, x) for x in self.combo_parts(i)))
        try:
            return super().stop_combo(i)
        finally:
            self.players[0].answers.pop('remove', None)

    def contest(self, i, line, permanent):
        parts = self.combo_parts(i) + [x for x in self.units(i) if x.commander]
        self.combo_context = next((x for x in parts if self.removal_legal(0, x)), None) if permanent else None
        try:
            return super().contest(i, line, permanent)
        finally:
            self.combo_context = None

    def counter_development(self, i, kind):
        if i and kind not in ('unit', 'commander'):
            self.opponent_noncreature(i)
        return super().counter_development(i, kind)

    def opponent_noncreature(self, i):
        if i in self.cast_noncreature:
            return
        self.cast_noncreature.add(i)
        for sentinel in self.permanents_named('Esper Sentinel'):
            for _ in range(self.trigger_count(sentinel)):
                def sentinel_trigger(s=sentinel, opponent=i):
                    power = max(0, s.power)
                    if self.can_spend(opponent, power) and self.players[opponent].mana >= power + 2:
                        self.spend(opponent, power, 'Esper Sentinel')
                    else:
                        self.draw('Esper Sentinel')
                with self.event_batch():
                    self.push('Esper Sentinel', sentinel_trigger)

    def opponent_entered(self, piece, seat):
        if piece.tapped or not ({'creature', 'artifact'} & piece.card_types):
            return
        for source in self.permanents_named('Charismatic Conqueror'):
            for _ in range(self.trigger_count(source)):
                def choice(p=piece, i=seat):
                    if (self.owner(p) == i and not p.phased and not p.tapped
                            and p.kind == 'unit' and 'haste' not in p.traits):
                        p.tapped = True
                        self.note('opponent_tap', player=i, id=p.uid)
                    else:
                        self.token('Vampire', 1, 1, ('white',), traits=('lifelink',), types=('Vampire',))
                with self.event_batch():
                    self.push('Charismatic Conqueror', choice)

    def add(self, i, kind, power=0, tough=0, traits=(), commander=False, token=False):
        x = super().add(i, kind, power, tough, traits, commander, token)
        if i and kind == 'land':
            # The portable opponent model may assign artifact to abstract
            # permanents. A generic land has no artifact subtype.
            x.card_types = {'land'}
        if (i and hasattr(self, 'pending') and hasattr(self, 'ids')
                and not getattr(self, 'defer_opponent_entry', False)):
            self.opponent_entered(x, i)
        return x

    def prevent_damage(self, source, target, amount):
        if amount <= 0:
            return 0
        if source.uid in self.prevented_step:
            return 0
        if source.uid in self.prevention:
            self.prevention.remove(source.uid)
            self.prevented_step.add(source.uid)
            self.note('prevent_damage', source=source.uid)
            return 0
        return amount

    def before_damage_step(self, i, step):
        self.prevented_step.clear()
        parent = getattr(super(), 'before_damage_step', None)
        snapshot = parent(i, step) if parent else None
        self.damage_sources = [(x, self.name(x), self.trigger_count(x))
                               for x in self.players[0].board if self.name(x) in
                               ('Grim Hireling', 'Professional Face-Breaker')]
        return snapshot

    def after_damage_step(self, i, hits, step, snapshot):
        parent = getattr(super(), 'after_damage_step', None)
        if parent:
            parent(i, hits, step, snapshot)
        if i != 0:
            return
        damaged = {j for _, j, amount in hits if amount > 0 and not self.damage_prevented(j)}
        with self.event_batch():
            for source, name, count in self.damage_sources:
                for _ in damaged:
                    for _ in range(count):
                        def reward(n=name):
                            for _ in range(2 if n == 'Grim Hireling' else 1):
                                self.treasure()
                        self.push(name, reward)

    def activate_facebreaker(self):
        if not self.has_card('Professional Face-Breaker') or not self.library:
            return False
        treasure = next((t for t in self.players[0].board
                         if self.name(t) == '@Treasure' and not t.phased), None)
        if treasure is None:
            return False
        # Only reserve a spell if this Treasure is actually needed to cast it.
        hand_costs = [(self.cards[k]['name'], self.card_cost(self.cards[k]['name']))
                      for k in self.hand if self.cards[k]['kind'] != 'land']
        affordable = {n for n, cost in hand_costs if self.mana_plan(cost) is not None}
        was_tapped = treasure.tapped
        treasure.tapped = True
        try:
            lost = {n for n, cost in hand_costs
                    if n in affordable and self.mana_plan(cost) is None}
        finally:
            treasure.tapped = was_tapped
        protection = {"Teferi's Protection", 'Flawless Maneuver', 'Boros Charm',
                      'Grand Crescendo', 'Flare of Fortitude', "Dawn's Truce"}
        if lost & protection or (lost and self.players[0].mana < 5):
            return False
        if not self.remove(treasure, 'sacrifice', 'Face-Breaker', 0):
            return False
        key = self.library.pop()
        self.zones.move(key, 'exile')
        self.exiled_playable.append(key)
        self.note('exile_playable', source='Professional Face-Breaker', card=key)
        self.sync_mana()
        return True

    def activate_extra(self):
        self.activate_utility()
        self.activate_stadium()
        self.activate_proliferate()
        for x in self.permanents_named('Yawgmoth, Thran Physician'):
            # Spend life for useful cards while preserving a safety margin.
            # Bound by the current board so sacrifice/death loops cannot run away.
            for _ in range(len(self.units(0))):
                victims = self.sacrifice_choices(x)
                if (not victims or self.players[0].life <= 5 or self.life_locked()
                        or self.sacrifice_cost_score(victims[0]) > 5 or not self.library):
                    break
                victim = victims[0]
                self.change_life(0, -1)
                with self.event_batch():
                    self.sacrifice_for_cost(victim, 'Yawgmoth')
                    targets = [u for u in self.units() if self.owner(u) != 0
                               and self.legal(u, 'exile', 0)]
                    if targets:
                        target = self.choose_target(0, targets)
                        self.weaken(target, 1, counters=True)
                    self.draw('Yawgmoth')
        for x in self.permanents_named('Grim Hireling'):
            treasure = [u for u in self.players[0].board if self.name(u) == '@Treasure' and not u.phased]
            targets = [u for u in self.units() if self.owner(u) != 0 and self.legal(u, 'exile', 0)
                       and 0 < u.tough <= len(treasure)]
            if targets and self.pay_mana('{B}', why='Grim Hireling'):
                target = self.choose_target(0, targets)
                with self.event_batch():
                    for t in treasure[:target.tough]:
                        self.remove(t, 'sacrifice', 'Grim Hireling', 0)
                    self.weaken(target, target.tough)
        self.refresh_board()

    def protection_from(self, target, source):
        if 'protection_humans' in target.traits and 'Human' in getattr(source, 'subtypes', ()):
            return True
        return super().protection_from(target, source)
