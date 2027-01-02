"""Additional Zurgo pilot paths for the approved card-level randomswap."""
from .tutor_review_rules import TutorPilot


class RandomswapPilot(TutorPilot):
    def main_action_score(self, key, default):
        score = super().main_action_score(key, default)
        if self.cards[key]['name'] != 'Welcoming Vampire':
            return score
        # Deploy the draw engine before an affordable qualifying creature.
        anthem = len(self.permanents_named("Warleader's Call"))
        cost = self.card_cost('Welcoming Vampire')
        for other in self.hand:
            if other == key or self.cards[other]['kind'] != 'unit':
                continue
            name = self.cards[other]['name']
            power = self.carddata[name].get('power', '')
            if str(power).isdigit() and int(power) + anthem <= 2:
                if self.mana_plan(cost + self.card_cost(name)) is not None:
                    return score + 5
        return score

    def reset_turn(self):
        super().reset_turn()
        self.vampire_seen = set()

    def refresh_board(self):
        super().refresh_board()
        for x in self.units(0):
            x.tough += getattr(self, 'swap_tough', {}).get(x.uid, 0)

    def finish(self):
        self.swap_tough = {}
        return super().finish()

    def entered(self, entering):
        own = self.owner(entering) == 0
        unit = entering.kind == 'unit'
        kira = [s for s in self.permanents_named('Kira Nerys, Firebrand') if s is not entering]
        attacks = getattr(self, 'swap_attacks', None)
        entry_target = getattr(self, '_swap_entry_target', None)
        if own and unit and entry_target is not None and attacks is not None:
            entering.tapped = True
            self.attacking[entering.uid] = entry_target
            attacks.append((entering, entry_target))
        elif own and unit and kira and attacks is not None and self.attacking and entering.uid not in self.attacking:
            target = min((i for i in self.live() if i != 0), key=lambda i: self.players[i].life, default=None)
            if target is not None:
                entering.tapped = True
                self.attacking[entering.uid] = target
                attacks.append((entering, target))
                self.note('kira_enter_attacking', id=entering.uid, target=target)
        super().entered(entering)
        if not own or not unit:
            return
        with self.event_batch():
            for s in kira:
                if s is entering:
                    continue
                def buff(x=entering):
                    if self.owner(x) == 0:
                        self.temp_power[x.uid] = self.temp_power.get(x.uid, 0) + 1
                        if not hasattr(self, 'swap_tough'):
                            self.swap_tough = {}
                        self.swap_tough[x.uid] = self.swap_tough.get(x.uid, 0) + 1
                        self.refresh_board()
                self.queue_ability(s, 'Kira Nerys, Firebrand', buff)
            for s in self.permanents_named('Welcoming Vampire'):
                seen = getattr(self, 'vampire_seen', set())
                if s is not entering and entering.power <= 2 and s.uid not in seen:
                    if not hasattr(self, 'vampire_seen'):
                        self.vampire_seen = set()
                    self.vampire_seen.add(s.uid)
                    self.queue_ability(s, 'Welcoming Vampire', lambda: self.draw('Welcoming Vampire'))
            for s in self.permanents_named('Goldnight Commander'):
                if s is entering:
                    continue
                def anthem():
                    if not hasattr(self, 'swap_tough'):
                        self.swap_tough = {}
                    for x in self.units(0):
                        self.temp_power[x.uid] = self.temp_power.get(x.uid, 0) + 1
                        self.swap_tough[x.uid] = self.swap_tough.get(x.uid, 0) + 1
                    self.refresh_board()
                self.queue_ability(s, 'Goldnight Commander', anthem)

    def after_attackers(self, i, attacks):
        if i != 0:
            return super().after_attackers(i, attacks)
        self.swap_attacks = attacks
        declared = list(attacks)
        with self.event_batch():
            for s in list(self.pieces(0)):
                name = self.name(s)
                if name == 'Winota, Joiner of Forces':
                    for a, target in declared:
                        if 'Human' not in getattr(a, 'subtypes', ()):
                            self.queue_ability(s, name, lambda j=target: self.winota_resolve(j),
                                               attack=True, caused_by_self=False)
                elif name == 'Mardu Ascendancy':
                    for a, target in declared:
                        if not a.token:
                            self.queue_ability(s, name, lambda j=target: self.add_attack_tokens(
                                attacks, 'Goblin', 1, 1, ('red',), j, types=('Goblin',), free_target=True),
                                attack=True, caused_by_self=False)
                elif name == 'Alesha, Who Smiles at Death' and any(a is s for a, _ in declared):
                    choices = self.alesha_choices()
                    key = max(choices, key=self.alesha_score) if choices else None
                    if key:
                        self.queue_ability(s, name, lambda k=key: self.alesha_resolve(k), attack=True)
            return super().after_attackers(i, attacks)

    def combat(self, i):
        try:
            return super().combat(i)
        finally:
            if i == 0:
                self.swap_attacks = None

    def enter_attacking_card(self, key, target, indestructible=False):
        if target not in self.live() or key not in self.cards:
            return None
        attacks = getattr(self, 'swap_attacks', None)
        if attacks is None:
            return None
        # Assign an entry target before ETB processing, including Kira's replacement.
        self._swap_entry_target = target
        try:
            x = self.create_card(key)
        finally:
            self._swap_entry_target = None
        return x

    def winota_resolve(self, target):
        top = self.library[-6:]
        hits = [k for k in top if 'Human' in self.carddata[self.cards[k]['name']]['type_line'].split(' — ')[-1].split()
                and self.cards[k]['kind'] == 'unit']
        chosen = max(hits, key=lambda k: self.reentry_score(k)) if hits else None
        for k in top:
            self.library.remove(k)
        rest = [k for k in top if k != chosen]
        self.r.shuffle(rest)
        self.library[0:0] = rest
        if chosen:
            x = self.enter_attacking_card(chosen, self.best_attack_target(target))
            if x:
                self.temp_traits[x.uid] = tuple(self.temp_traits.get(x.uid, ())) + ('indestructible',)
                self.refresh_board()
                self.note('winota_hit', card=chosen)
        else:
            self.note('winota_miss')

    def best_attack_target(self, fallback):
        return fallback if fallback in self.live() else next((i for i in self.live() if i != 0), None)

    def reentry_score(self, key):
        name = self.cards[key]['name']
        return {'Myrel, Shield of Argive': 8, 'Delney, Streetwise Lookout': 7,
                'Esper Sentinel': 5, "Caesar, Legion's Emperor": 9,
                'Adeline, Resplendent Cathar': 8}.get(name, self.cards[key]['cost'])

    def alesha_choices(self):
        return [k for k, zone in self.zones.locations.items() if zone == 'graveyard'
                and k in self.cards and self.cards[k]['kind'] == 'unit'
                and str(self.carddata[self.cards[k]['name']].get('power', '')).isdigit()
                and int(self.carddata[self.cards[k]['name']]['power']) <= 2]

    def alesha_score(self, key):
        return self.reentry_score(key)

    def alesha_resolve(self, key):
        if key not in self.alesha_choices():
            return
        cost = next((c for c in ('{W}{W}', '{W}{B}', '{B}{B}') if self.mana_plan(c) is not None), None)
        target = self.best_attack_target(None)
        if cost and target is not None and self.pay_mana(cost, why='Alesha'):
            self.enter_attacking_card(key, target)
            self.note('alesha_return', card=key)

    def attack_willingness(self, i, x):
        if i == 0 and self.name(x) in ('Alesha, Who Smiles at Death', 'Winota, Joiner of Forces'):
            return 100
        return super().attack_willingness(i, x)

    def create_card(self, key):
        x = super().create_card(key)
        if self.cards[key]['name'] == 'Kira Nerys, Firebrand':
            x.base_traits = tuple(x.base_traits) + ('trample',)
            self.refresh_board()
        return x

    def after_blocks(self, i, attacks, blocks):
        parent = getattr(super(), 'after_blocks', None)
        if parent:
            parent(i, attacks, blocks)
        if i != 0:
            return
        for s in list(self.permanents_named('Mardu Ascendancy')):
            saved = 0
            for a, _ in attacks:
                bs = [b for b in blocks.get(a.uid, ()) if self.owner(b) is not None]
                incoming = sum(b.power for b in bs)
                if ('indestructible' not in a.traits and incoming >= a.tough - a.damage
                        and incoming < a.tough - a.damage + 3):
                    saved += self.value(a)
            if saved >= 2 and self.remove(s, 'sacrifice', 'Mardu Ascendancy', 0):
                if not hasattr(self, 'swap_tough'):
                    self.swap_tough = {}
                for x in self.units(0):
                    self.swap_tough[x.uid] = self.swap_tough.get(x.uid, 0) + 3
                self.refresh_board()
                self.note('mardu_ascendancy_sacrifice')
