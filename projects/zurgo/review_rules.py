"""Reviewed Zurgo abilities on Lab pieces. No alternate game loop.

The supported set describes the implemented diagnostic paths, not full
submitted-deck readiness. See VALIDATION_REVIEW.md for remaining cases.
"""
from collections import Counter
from .review_mana import ManaRules, ROCKS


class ZurgoRules(ManaRules):
    def permanents_named(self, name):
        return [x for x in self.players[0].board
                if not x.phased and self.name(x) == name]

    def has_card(self, name):
        return bool(self.permanents_named(name))

    def trigger_count(self, source, attacking=False):
        count = 1
        if source.kind == 'unit' and source.power <= 2 and self.has_card('Delney, Streetwise Lookout'):
            count += 1
        if attacking:
            count += len(self.permanents_named('Isshin, Two Heavens as One'))
            count += sum(getattr(x, 'mode', '') == 'Mardu'
                         for x in self.permanents_named('Windcrag Siege'))
        return count

    def token(self, label, power, toughness, colors=(), *, attacking=None,
              delayed=False, traits=(), types=()):
        count = 2 ** (len(self.permanents_named('Mondrak, Glory Dominus')) +
                      len(self.permanents_named('Elspeth, Storm Slayer')))
        made = []
        for _ in range(count):
            x = self.add(0, 'unit' if toughness else 'token_artifact',
                         power, toughness, tuple(traits) + tuple(colors), token=True)
            x.label = '@' + label
            x.subtypes = set(types)
            x.tapped = attacking is not None
            x.delayed = delayed
            if attacking is not None:
                self.attacking[x.uid] = attacking
            made.append(x)
        # Tokens in a batch enter together before their triggers resolve.
        self.refresh_board()
        for x in made:
            self.entered(x)
        return made

    def entered(self, entering):
        for source in list(self.players[0].board):
            n = self.name(source)
            if source is entering:
                continue
            copies = self.trigger_count(source)
            if n == 'Purphoros, God of the Forge' and entering.kind == 'unit':
                self.hit_all(2 * copies, damage=True, source=source)
            elif n == 'General Kreat, the Boltbringer' and entering.kind == 'unit':
                self.hit_all(copies, damage=True, source=source)
            elif n == "Warleader's Call" and entering.kind == 'unit':
                self.hit_all(1, damage=True, source=source)
            elif n == 'Elas il-Kor, Sadistic Pilgrim' and entering.kind == 'unit':
                self.players[0].life += copies
            elif n == 'Belladonna Took' and entering.token:
                for _ in range(copies):
                    count = self.belladonna_counts.get(source.uid, 0) + 1
                    self.belladonna_counts[source.uid] = count
                    if count == 1:
                        self.players[0].life += 1
                    elif count == 2:
                        self.draw('Belladonna Took')
                    elif count == 3:
                        for unit in self.units(0):
                            unit.plus_counters = getattr(unit, 'plus_counters', 0) + 1
                self.refresh_board()

    def hit_all(self, amount, *, damage=False, source=None):
        for i in self.live():
            if i != 0:
                self.players[i].life -= amount
        self.note('zurgo_effect', amount=amount, damage=damage,
                  source=self.name(source) if source else 'trigger')

    def remove(self, x, mode, cause, actor):
        owner = self.owner(x)
        if owner != 0 or mode == 'phase' or x.phased:
            devils = self.permanents_named('Mayhem Devil') if mode == 'sacrifice' else []
            counts = sum(self.trigger_count(s) for s in devils)
            ok = super().remove(x, mode, cause, actor)
            if ok:
                self.ping_many(counts)
            return ok
        board = list(self.players[0].board)
        z = sum(self.trigger_count(s) for s in board if self.name(s) == 'Zurgo Stormrender')
        elas = sum(self.trigger_count(s) for s in board
                   if self.name(s) == 'Elas il-Kor, Sadistic Pilgrim' and s is not x)
        plunder = sum(self.trigger_count(s) for s in board
                      if self.name(s) == 'Pitiless Plunderer' and s is not x)
        devils = sum(self.trigger_count(s) for s in board
                     if self.name(s) == 'Mayhem Devil') if mode == 'sacrifice' else 0
        attacking = x.uid in self.attacking
        ok = super().remove(x, mode, cause, actor)
        if not ok:
            return False
        self.attacking.pop(x.uid, None)
        self.ping_many(devils)
        if x.token and x.kind == 'unit' and z:
            self.note('zurgo_trigger', mode='draw' if attacking else 'drain', token=x.uid)
            if attacking:
                for _ in range(z):
                    self.draw('Zurgo Stormrender')
            else:
                self.hit_all(z)
        if x.kind == 'unit' and mode in ('destroy', 'sacrifice', 'combat', 'die'):
            if elas:
                self.hit_all(elas)
            for _ in range(plunder):
                self.treasure()
        self.refresh_board()
        return True

    def ping_many(self, count):
        for _ in range(count):
            foes = [i for i in self.live() if i != 0]
            if not foes:
                break
            target = min(foes, key=lambda i: self.players[i].life)
            self.players[target].life -= 1
            self.note('zurgo_ping', target=target)

    def can_block(self, attacker, blocker):
        if (self.owner(attacker) == 0 and attacker.power <= 2
                and self.has_card('Delney, Streetwise Lookout') and blocker.power >= 3):
            return False
        return super().can_block(attacker, blocker)

    def prevent_unit_damage(self, target, source):
        return (self.owner(target) == 0 and target.uid in self.attacking
                and self.has_card('Dolmen Gate'))

    def answer(self, i, kind, why):
        if i != 0 and self.active == 0 and (
            self.has_card('Voice of Victory') or self.has_card('Myrel, Shield of Argive')
        ):
            return False
        return super().answer(i, kind, why)

    def treasure(self):
        # Treasure is noncreature, so its departure cannot trigger Zurgo.
        count = 2 ** (len(self.permanents_named('Mondrak, Glory Dominus')) +
                      len(self.permanents_named('Elspeth, Storm Slayer')))
        result = []
        for _ in range(count):
            x = self.add(0, 'treasure', token=True)
            x.label = '@Treasure'
            x.card_types = {'artifact'}
            result.append(x)
        for x in result:
            self.entered(x)
        return result

    def ping(self, source):
        targets = [i for i in self.live() if i != 0]
        if targets:
            i = min(targets, key=lambda j: self.players[j].life)
            self.players[i].life -= 1
            self.note('zurgo_ping', source=self.name(source), target=i)

    def after_attackers(self, i, attacks):
        parent = getattr(super(), 'after_attackers', None)
        if parent:
            parent(i, attacks)
        if i != 0:
            return
        declared = list(attacks)
        self.attacking.update({x.uid: j for x, j in declared})
        living = [j for j in self.live() if j != 0]
        for source in list(self.players[0].board):
            n = self.name(source)
            targets = [j for x, j in declared if x is source]
            copies = self.trigger_count(source, attacking=True)
            if targets and n in ('Zurgo Stormrender', 'Stadium Headliner', 'Voice of Victory'):
                for _ in range(copies):
                    for x in self.token('Warrior', 1, 1, ('red',), attacking=targets[0],
                                        delayed=True, types=('Warrior',)):
                        attacks.append((x, targets[0]))
                    if n == 'Voice of Victory':
                        for x in self.token('Warrior', 1, 1, ('red',), attacking=targets[0],
                                            delayed=True, types=('Warrior',)):
                            attacks.append((x, targets[0]))
            elif n == 'Adeline, Resplendent Cathar' and declared:
                for _ in range(copies):
                    for j in living:
                        for x in self.token('Human', 1, 1, ('white',), attacking=j,
                                            types=('Human',)):
                            attacks.append((x, j))
            elif n == 'Ainok Strike Leader' and any(
                x is source or x.commander for x, _ in declared):
                for _ in range(copies):
                    for j in living:
                        for x in self.token('Goblin', 1, 1, ('red',), attacking=j,
                                            types=('Goblin',)):
                            attacks.append((x, j))
            elif n == 'Anim Pakal, Thousandth Moon' and any(
                'Gnome' not in getattr(x, 'subtypes', set()) for x, _ in declared):
                for _ in range(copies):
                    source.plus_counters = getattr(source, 'plus_counters', 0) + 1
                    self.refresh_board()
                    j = declared[0][1]
                    for x in self.token('Gnome', 1, 1, (), attacking=j,
                                        types=('Gnome', 'Artifact')):
                        attacks.append((x, j))
            elif n == 'General Kreat, the Boltbringer' and any(
                    'Goblin' in getattr(a, 'subtypes', set()) for a, _ in declared):
                for _ in range(copies):
                    j = declared[0][1]
                    for x in self.token('Goblin', 1, 1, ('red',), attacking=j, types=('Goblin',)):
                        attacks.append((x, j))
            elif n == 'Myrel, Shield of Argive' and targets:
                for _ in range(copies):
                    count = sum('Soldier' in getattr(x, 'subtypes', set()) for x in self.units(0))
                    for _ in range(count):
                        self.token('Soldier', 1, 1, (), types=('Soldier', 'Artifact'))
            elif n == 'Arabella, Abandoned Doll' and targets:
                for _ in range(copies):
                    amount = sum(x.power <= 2 for x in self.units(0))
                    self.hit_all(amount, damage=True, source=source)
                    self.players[0].life += amount
        self.refresh_board()

    def sacrifice(self, outlet, victim, color='B'):
        n = self.name(outlet)
        valid = ("Ashnod's Altar", 'Phyrexian Altar', 'Goblin Bombardment',
                 'Viscera Seer', 'Warren Soultrader', 'Phyrexian Tower',
                 'Ainok Strike Leader')
        if (n not in valid or outlet not in self.players[0].board or outlet.phased
                or victim not in self.units(0)):
            return False
        if n == 'Warren Soultrader' and (victim is outlet or self.players[0].life < 1):
            return False
        if n == 'Phyrexian Tower' and outlet.tapped:
            return False
        if n == 'Phyrexian Altar' and color not in 'WBRGC':
            return False
        if n == 'Ainok Strike Leader' and victim is not outlet:
            return False
        if n == 'Warren Soultrader':
            self.players[0].life -= 1
        if n == 'Phyrexian Tower':
            outlet.tapped = True
        if not self.remove(victim, 'sacrifice', n, 0):
            return False
        if n == "Ashnod's Altar":
            self.floating.extend('CC')
        elif n == 'Phyrexian Altar':
            self.floating.append(color)
        elif n == 'Phyrexian Tower':
            self.floating.extend('BB')
        elif n == 'Goblin Bombardment':
            self.ping(outlet)
        elif n == 'Warren Soultrader':
            self.treasure()
        elif n == 'Ainok Strike Leader':
            for x in self.units(0):
                if x.token:
                    x.shield = 'indestructible'
        elif n == 'Viscera Seer' and self.library:
            # Scry is a look at the actual top card, not future draw knowledge.
            top = self.library[-1]
            if self.cards[top]['kind'] == 'land' and len(self.lands()) >= 5:
                self.library.insert(0, self.library.pop())
        self.sync_mana()
        return True

    def recon(self, target):
        if not self.has_card('Reconnaissance') or target.uid not in self.attacking:
            return False
        if target.shield == 'shroud' or 'shroud' in target.traits:
            return False
        self.attacking.pop(target.uid)
        target.tapped = False
        self.note('reconnaissance', target=target.uid)
        return True
