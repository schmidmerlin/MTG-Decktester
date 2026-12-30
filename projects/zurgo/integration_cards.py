"""Card faces, permanents and activated abilities on the Lab board."""
from .integration_combat import AJANI, SEPH, ROOM

FELL = 'Fell the Profane // Fell Mire'
MALAKIR = 'Malakir Rebirth // Malakir Mire'
ELSPETH = 'Elspeth, Storm Slayer'
MARDU = 'Mardu Siegebreaker'
FIRE = 'Firebender Ascension'


class CardRules:
    def init_cards(self):
        self.copy_names = {}
        self.exile_snapshots = {}
        self.exile_link_refs = {}
        self.walker_used = set()
        self.exiled_playable = []
        self.cast_noncreature = set()
        self.first_spells = set()
        self.fire_mana = []
        self.temp_power = {}
        self.temp_traits = {}
        self.prevention = []

    def name(self, piece):
        return self.copy_names.get(piece.uid) or super().name(piece)

    def face_data(self, name, face=0):
        card = self.carddata[name]
        return card.get('card_faces', [card])[face]

    def card_cost(self, name, face=0):
        return self.face_data(name, face).get('mana_cost') or ''

    def create_card(self, key):
        name = self.cards[key]['name']
        if name not in (AJANI, SEPH, ROOM, ELSPETH):
            x = super().create_card(key)
        else:
            face = self.face_data(name)
            typ = face['type_line']
            if 'Creature' in typ:
                x = self.add(0, 'unit', int(face['power']), int(face['toughness']),
                             self.face_traits(face), commander=False)
            else:
                x = self.add(0, 'walker' if 'Planeswalker' in typ else 'engine')
            self.ids[x.uid] = key
            x.face = 0
            x.subtypes = set(typ.split(' — ')[-1].split()) if ' — ' in typ else set()
            x.card_types = {t.lower() for t in ('Creature', 'Enchantment', 'Planeswalker')
                            if t in typ}
            if name == ELSPETH:
                x.loyalty = 5
            if name == ROOM:
                x.doors = {'shop'}
            self.refresh_board()
            self.entered(x)
        self.zones.move(key, 'battlefield')
        if name == 'Skullclamp':
            x.kind = 'gear'
            x.card_types = {'artifact'}
        if name == FIRE:
            with self.event_batch():
                self.push('Firebender Ascension enters',
                          lambda: self.token('Soldier', 2, 2, ('red',), types=('Soldier', 'firebending')))
        return x

    @staticmethod
    def face_traits(face):
        words = {'first strike': 'first', 'double strike': 'double'}
        traits = [words.get(k.lower(), k.lower()) for k in face.get('keywords', ())
                  if k.lower() in ('flying', 'haste', 'vigilance', 'first strike',
                                   'double strike', 'lifelink', 'deathtouch', 'indestructible', 'menace')]
        traits += [{'W': 'white', 'B': 'black', 'R': 'red'}[c]
                   for c in face.get('colors', ()) if c in 'WBR']
        if face.get('name') == 'Yawgmoth, Thran Physician':
            traits.append('protection_humans')
        return tuple(traits)

    def entered(self, entering):
        with self.event_batch():
            super().entered(entering)
            n = self.name(entering)
            if n == AJANI and not getattr(entering, 'face', 0):
                self.queue_ability(entering, 'Ajani enters',
                                   lambda: self.token('Cat Warrior', 2, 1, ('white',),
                                                      types=('Cat', 'Warrior')))
            if n == SEPH and not getattr(entering, 'face', 0):
                self.queue_ability(entering, 'Sephiroth enters',
                                   lambda: self.seph_sacrifice(entering))
            if n == MARDU:
                self.queue_ability(entering, 'Mardu Siegebreaker enters',
                                   lambda: self.link_creature(entering))
            if entering.kind == 'unit' and 'Cat' in getattr(entering, 'subtypes', ()):
                pass

    def transform(self, x):
        if self.owner(x) != 0:
            return
        n = self.name(x)
        x.face = 1
        face = self.face_data(n, 1)
        x.kind = 'walker' if 'Planeswalker' in face['type_line'] else 'unit'
        x.card_types = {'planeswalker'} if x.kind == 'walker' else {'creature'}
        x.subtypes = set(face['type_line'].split(' — ')[-1].split())
        x.base_power = int(face.get('power') or 0)
        x.base_tough = int(face.get('toughness') or 0)
        x.base_traits = self.face_traits(face)
        if x.kind == 'walker':
            x.loyalty = int(face.get('loyalty') or 3)
        self.refresh_board()
        self.note('transform', card=n, id=x.uid)

    def ajani_transform(self, source):
        # A queued trigger cannot exile and return a source that already left.
        # A token copy also cannot return from exile.
        key = self.ids.get(source.uid)
        if self.owner(source) != 0 or key is None or source.token:
            return
        if not self.remove(source, 'exile', 'Ajani transform', 0):
            return
        x = self.add(0, 'walker')
        self.ids[x.uid] = key
        self.transform(x)

    def return_card(self, key, tapped=False):
        x = self.create_card(key)
        x.tapped = tapped
        return x

    def link_creature(self, source):
        # The duration has already ended if the source left before ETB resolves.
        if self.owner(source) != 0:
            return
        choices = [x for x in self.units(0) if x is not source and not x.token
                   and x.uid in self.ids and self.legal(x, 'exile', 0)]
        if not choices:
            return
        # Copying a legendary creature usually loses the attacking copy to
        # the legend rule. Prefer useful ETB effects or nonlegendary copies.
        def score(x):
            name = self.name(x)
            legendary = 'Legendary' in self.carddata.get(name, {}).get('type_line', '')
            etb = name in ('Ajani, Nacatl Pariah // Ajani, Nacatl Avenger',
                           'Sephiroth, Fabled SOLDIER // Sephiroth, One-Winged Angel',
                           'Firebender Ascension', 'Mardu Siegebreaker')
            return (not legendary or etb, etb, self.value(x))
        target = max(choices, key=score)
        key = self.ids[target.uid]
        if self.remove(target, 'exile', 'Mardu Siegebreaker', 0):
            ref = self.zones.move(key, 'exile')
            self.exile_snapshots[key] = target
            self.exiled_links[source.uid] = key
            self.exile_link_refs[source.uid] = ref

    def copy_token(self, original, *, attacking=None, delayed=False):
        count = 2 ** (len(self.permanents_named('Mondrak, Glory Dominus'))
                      + len(self.permanents_named(ELSPETH)))
        made = []
        with self.event_batch():
            for _ in range(count):
                x = self.add(0, original.kind, original.base_power, original.base_tough,
                             original.base_traits, token=True)
                self.copy_names[x.uid] = self.name(original)
                x.subtypes = set(getattr(original, 'subtypes', ()))
                x.card_types = set(original.card_types)
                x.face = getattr(original, 'face', 0)
                x.tapped = attacking is not None
                x.delayed = delayed
                if attacking is not None:
                    self.attacking[x.uid] = attacking
                made.append(x)
            self.refresh_board()
            for x in made:
                self.entered(x)
            self.legend_rule()
        return made

    def legend_rule(self):
        groups = {}
        for x in self.players[0].board:
            n = self.name(x)
            if not x.phased and 'Legendary' in self.carddata.get(n, {}).get('type_line', ''):
                groups.setdefault(n, []).append(x)
        events = [(x, 'legend', 'legend_rule', 0) for group in groups.values()
                  for x in sorted(group, key=lambda p: (p.token, p.uid))[1:]]
        if events:
            self.remove_many(events)

    def sacrifice_for_cost(self, victim, reason):
        if victim not in self.units(0):
            return False
        return self.remove(victim, 'sacrifice', reason, 0)

    def sacrifice_cost_score(self, x):
        """Lower scores are cheaper to sacrifice at this point in the turn."""
        attacking = x.uid in self.attacking
        delayed = getattr(x, 'delayed', False)
        return (self.value(x) + (5 if not x.token else 0)
                + (max(0, x.power) if attacking else 0)
                - (3 if delayed and not attacking else 0))

    def sacrifice_choices(self, source):
        return sorted((x for x in self.units(0) if x is not source),
                      key=self.sacrifice_cost_score)

    def seph_sacrifice(self, source):
        choices = self.sacrifice_choices(source)
        if choices and self.sacrifice_cost_score(choices[0]) <= 6:
            if self.sacrifice_for_cost(choices[0], 'Sephiroth'):
                self.draw('Sephiroth')

    def activate_walkers(self):
        for x in list(self.players[0].board):
            if x.kind != 'walker' or x.uid in self.walker_used:
                continue
            n = self.name(x)
            self.walker_used.add(x.uid)
            if n == ELSPETH:
                targets = [u for u in self.units() if self.owner(u) != 0
                           and getattr(u, 'mana_value', 0) >= 3 and self.legal(u, 'destroy', 0)]
                if targets and x.loyalty >= 3 and max(map(self.value, targets)) >= 7:
                    x.loyalty -= 3
                    self.remove(self.choose_target(0, targets), 'destroy', 'Elspeth', 0)
                elif len(self.units(0)) >= 3:
                    for u in self.units(0):
                        u.plus_counters = getattr(u, 'plus_counters', 0) + 1
                        self.grant_trait(u, 'flying', until_next=True)
                else:
                    x.loyalty += 1
                    self.token('Soldier', 1, 1, ('white',), types=('Soldier',))
            elif n == AJANI and getattr(x, 'face', 0):
                cats = [u for u in self.units(0) if 'Cat' in getattr(u, 'subtypes', ())]
                enemies = [i for i in self.live() if i != 0]
                if x.loyalty >= 4 and enemies and any(
                        len(self.pieces(i)) >= 4 for i in enemies):
                    x.loyalty -= 4
                    events = []
                    for i in enemies:
                        permanents = [p for p in self.pieces(i) if p.kind != 'land']
                        keep = set()
                        for typ in ('artifact', 'creature', 'enchantment', 'planeswalker'):
                            options = [p for p in permanents if typ in p.card_types]
                            if options:
                                keep.add(max(options, key=self.value).uid)
                        events.extend((p, 'sacrifice', 'Ajani', i) for p in permanents if p.uid not in keep)
                    self.remove_many(events)
                elif cats:
                    x.loyalty += 2
                    for u in cats:
                        u.plus_counters = getattr(u, 'plus_counters', 0) + 1
                else:
                    self.token('Cat Warrior', 2, 1, ('white',), types=('Cat', 'Warrior'))
                    if any('red' in u.traits for u in self.players[0].board if u is not x):
                        targets = [u for u in self.units() if self.owner(u) != 0]
                        amount = len(self.units(0))
                        if targets:
                            target = self.choose_target(0, targets)
                            target.damage += amount
                            if target.damage >= target.tough:
                                self.remove(target, 'destroy', 'Ajani', 0)
                        elif enemies:
                            self.change_life(min(enemies, key=lambda i: self.players[i].life), -amount)
        self.refresh_board()
        self.state_actions()

    def grant_trait(self, x, trait, until_next=False):
        dest = self.temp_traits.setdefault(x.uid, set())
        dest.add(trait)
        if until_next:
            self.long_traits.setdefault(x.uid, set()).add(trait)

    def activate_room(self):
        for x in self.permanents_named(ROOM):
            doors = getattr(x, 'doors', set())
            if 'gallery' not in doors and len(self.units(0)) >= 4:
                if self.pay_mana('{4}{W}{W}', why='unlock:Porcelain Gallery'):
                    doors.add('gallery')
                    self.refresh_board()
                    self.note('unlock', card=ROOM, door='gallery')
            if 'shop' not in doors and self.pay_mana('{1}{W}', why="unlock:Dollmaker's Shop"):
                doors.add('shop')
                self.note('unlock', card=ROOM, door='shop')

    def activate_utility(self):
        for x in self.permanents_named('Minas Tirith'):
            if not x.tapped and self.attacked_count >= 2 and self.pay_with_exclusion(x, '{1}{W}'):
                x.tapped = True
                self.sync_mana()
                self.draw('Minas Tirith')
        for x in self.permanents_named('Shizo, Death\'s Storehouse'):
            z = next((u for u in self.units(0) if u.commander and 'fear' not in u.traits), None)
            if z and not x.tapped and 'shroud' not in z.traits and self.pay_with_exclusion(x, '{B}'):
                x.tapped = True
                self.grant_trait(z, 'fear')
                self.refresh_board()

    def pay_with_exclusion(self, x, cost):
        was = x.tapped
        x.tapped = True
        held = [u for u in self.lands() if u is not x and not u.tapped and
                self.name(u) in ('Minas Tirith', "Shizo, Death's Storehouse", 'Phyrexian Tower')]
        for u in held:
            u.tapped = True
        if self.mana_plan(cost) is None:
            for u in held:
                u.tapped = False
            held = []
        ok = self.pay_mana(cost, why='land_ability')
        for u in held:
            u.tapped = False
        x.tapped = was
        self.sync_mana()
        return ok
