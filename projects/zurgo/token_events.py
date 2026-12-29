"""Zurgo token events on the existing Game board.

This mixin is an integration component. The casting and combat driver must call
these methods at the appropriate priority windows before a run can be enabled.
"""
from dataclasses import dataclass


@dataclass(frozen=True)
class TokenSpec:
    name: str
    power: int
    toughness: int
    types: frozenset
    colors: frozenset = frozenset()
    attacking: bool = False
    tapped: bool = False
    sacrifice_end: bool = False
    haste: bool = False


MOBILIZED = TokenSpec('Warrior', 1, 1, frozenset({'Creature', 'Warrior'}),
                      frozenset('R'), True, True, True)
TREASURE = TokenSpec('Treasure', 0, 0, frozenset({'Artifact', 'Treasure'}))


class ZurgoEvents:
    def z_count(self, name):
        return sum(not p['token'] and p['n'] == name for p in self.board)

    def z_trigger_count(self, source):
        # Delney applies to triggered abilities of creatures with power <= 2.
        return 1 + int(source['cre'] and self.effective_power(source) <= 2
                       and bool(self.z_count('Delney, Streetwise Lookout')))

    def z_loss(self, amount):
        for i, life in enumerate(self.hp):
            if life > 0:
                self.hp[i] -= amount
                if hasattr(self, 'table'):
                    self.table.players[i + 1].life -= amount

    def z_create(self, spec, count=1):
        if count < 0:
            raise ValueError('Negative token count')
        doublers = self.z_count('Mondrak, Glory Dominus') + self.z_count('Elspeth, Storm Slayer')
        made = []
        for _ in range(count * 2 ** doublers):
            self.nonce += 1
            p = dict(id=self.nonce, n='@' + spec.name, cre='Creature' in spec.types,
                     human='Human' in spec.types, p=spec.power, t=spec.toughness,
                     turn=self.turn, tap=spec.tapped, token=spec.name, counters=0,
                     buff=0, equip=None, land=False, types=spec.types,
                     colors=spec.colors, attacking=spec.attacking,
                     haste=spec.haste, sacrifice_end=spec.sacrifice_end)
            self.board.append(p)
            self.tokens += 1
            made.append(p)
        # All tokens enter together. The whole batch is visible to triggers.
        for p in made:
            self.z_enter(p)
        return made

    def z_enter(self, entering):
        for source in list(self.board):
            name = source['n']
            copies = self.z_trigger_count(source)
            if name == 'Purphoros, God of the Forge' and entering['cre'] and source is not entering:
                for _ in range(copies):
                    # Damage to each opponent, as opposed to loss of life.
                    for i, life in enumerate(self.hp):
                        if life > 0:
                            self.hp[i] -= 2
                            if hasattr(self, 'table'):
                                self.table.players[i + 1].life -= 2
            elif name == 'General Kreat, the Boltbringer' and entering['cre'] and source is not entering:
                for _ in range(copies):
                    for i, life in enumerate(self.hp):
                        if life > 0:
                            self.hp[i] -= 1
                            if hasattr(self, 'table'):
                                self.table.players[i + 1].life -= 1
            elif name == 'Belladonna Took' and entering.get('token'):
                for _ in range(copies):
                    count = getattr(self, 'belladonna_resolved', 0) + 1
                    self.belladonna_resolved = count
                    if count == 1:
                        self.life += 1
                    elif count == 2:
                        self.draw(source=name)
                    elif count == 3:
                        for creature in self.creatures():
                            creature['counters'] += 1
            elif name == "Warleader's Call" and entering['cre']:
                for i, life in enumerate(self.hp):
                    if life > 0:
                        self.hp[i] -= 1
                        if hasattr(self, 'table'):
                            self.table.players[i + 1].life -= 1
            elif name == 'Elas il-Kor, Sadistic Pilgrim' and entering['cre'] and source is not entering:
                self.life += copies

    def z_leave(self, permanents, *, sacrifice=False, destination='graveyard'):
        ids = [p['id'] for p in permanents]
        if len(set(ids)) != len(ids) or any(p not in self.board for p in permanents):
            raise ValueError('Invalid departure batch')
        before = list(self.board)
        # Leaves-the-battlefield triggers use the pre-event battlefield.
        zurgos = [p for p in before if p['n'] == 'Zurgo Stormrender']
        z_copies = sum(self.z_trigger_count(p) for p in zurgos)
        elas = sum(self.z_trigger_count(p) for p in before
                   if p['n'] == 'Elas il-Kor, Sadistic Pilgrim')
        plunderers = sum(self.z_trigger_count(p) for p in before
                         if p['n'] == 'Pitiless Plunderer')
        mayhem = sum(self.z_trigger_count(p) for p in before
                     if p['n'] == 'Mayhem Devil') if sacrifice else 0
        for p in permanents:
            self.board.remove(p)
            if destination == 'graveyard' and not p['token'] and p['n'] != 'Zurgo Stormrender':
                self.grave.append(p['n'])
        for p in permanents:
            for _ in range(mayhem):
                self.z_ping()
            if p['token'] and p['cre']:
                if p.get('attacking'):
                    self.draw(z_copies, source='Zurgo Stormrender')
                else:
                    self.z_loss(z_copies)
            if p['cre'] and destination == 'graveyard':
                if any(q['n'] == 'Elas il-Kor, Sadistic Pilgrim' and q is p for q in before):
                    # Elas triggers only for another creature.
                    self.z_loss(max(0, elas - self.z_trigger_count(p)))
                else:
                    self.z_loss(elas)
                if p['n'] != 'Pitiless Plunderer':
                    self.z_create(TREASURE, plunderers)
                else:
                    self.z_create(TREASURE, max(0, plunderers - self.z_trigger_count(p)))
        return len(permanents)

    def z_ping(self, target=None):
        """Deal one damage to a living opponent in the abstract pod."""
        living = [i for i, hp in enumerate(self.hp) if hp > 0]
        if target is None:
            target = min(living, key=lambda i: self.hp[i]) if living else None
        if target not in living:
            if target is None:
                return
            raise ValueError('Illegal damage target')
        self.hp[target] -= 1
        if hasattr(self, 'table'):
            self.table.players[target + 1].life -= 1

    def z_sacrifice(self, outlet, victim, *, target=None, color='B'):
        """Activate supported creature-sacrifice outlets in the current window.

        Caller must establish timing and target legality for the active window.
        This helper handles resource costs and the resulting state changes.
        """
        names = {"Ashnod's Altar", 'Phyrexian Altar', 'Phyrexian Tower',
                 'Goblin Bombardment', 'Warren Soultrader', 'Viscera Seer'}
        if outlet not in self.board or outlet['n'] not in names:
            raise ValueError('Unavailable outlet')
        if victim not in self.board or not victim['cre']:
            raise ValueError('Illegal sacrifice')
        name = outlet['n']
        if name == 'Phyrexian Tower' and (outlet['tap'] or not outlet['land']):
            raise ValueError('Tower cannot be tapped')
        if name == 'Warren Soultrader' and (victim is outlet or self.life < 1):
            raise ValueError('Cannot pay Soultrader cost')
        if name == 'Phyrexian Altar' and color not in set('WUBRG'):
            raise ValueError('Invalid mana colour')
        if name == 'Goblin Bombardment':
            living = [i for i, hp in enumerate(self.hp) if hp > 0]
            if target is not None and target not in living:
                raise ValueError('Illegal damage target')
        if name == 'Phyrexian Tower':
            outlet['tap'] = True
        if name == 'Warren Soultrader':
            self.life -= 1
        self.z_leave([victim], sacrifice=True)
        if name == "Ashnod's Altar":
            self.pool.extend('CC')
        elif name == 'Phyrexian Altar':
            self.pool.append(color)
        elif name == 'Phyrexian Tower':
            self.pool.extend('BB')
        elif name == 'Goblin Bombardment':
            self.z_ping(target)
        elif name == 'Warren Soultrader':
            self.z_create(TREASURE)
        elif name == 'Viscera Seer' and self.lib:
            # Scry 1 using only the inspected top card.
            top = self.lib[-1]
            if self.bottom_score(top) < 2:
                self.lib.insert(0, self.lib.pop())

    def z_recon(self, p):
        if not self.z_count('Reconnaissance') or p not in self.board or not p.get('attacking'):
            raise ValueError('No legal Reconnaissance target')
        p['attacking'] = False
        p['tap'] = False

    def z_end_step(self):
        # Combat has already ended. A delayed sacrifice sees no attacking token.
        due = [p for p in self.board if p.get('sacrifice_end')]
        for p in self.board:
            p['attacking'] = False
        if due:
            self.z_leave(due, sacrifice=True)
