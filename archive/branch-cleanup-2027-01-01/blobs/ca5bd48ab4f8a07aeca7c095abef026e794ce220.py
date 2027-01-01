"""Declared-attack trigger component for the Zurgo Game board.

Only the listed abilities are supported. The future combat driver supplies
legal attackers and their defending players, then handles blockers and damage.
"""
from token_events import TokenSpec

SPECS = {
    'Citizen': TokenSpec('Citizen', 1, 1, frozenset({'Creature', 'Citizen'}), frozenset('GW')),
    'Warrior': TokenSpec('Warrior', 1, 1, frozenset({'Creature', 'Warrior'}),
                         frozenset('R'), True, True, True),
    'Human': TokenSpec('Human', 1, 1, frozenset({'Creature', 'Human'}),
                       frozenset('W'), True, True),
    'Goblin': TokenSpec('Goblin', 1, 1, frozenset({'Creature', 'Goblin'}),
                        frozenset('R'), True, True),
    'Gnome': TokenSpec('Gnome', 1, 1, frozenset({'Creature', 'Artifact', 'Gnome'}),
                       frozenset(), True, True),
    'Soldier': TokenSpec('Soldier', 1, 1, frozenset({'Creature', 'Soldier'}),
                          frozenset('W'), True, True),
}


class ZurgoAttacks:
    def z_types(self, p):
        if p['token']:
            return p.get('types', frozenset())
        return frozenset(self.card_type(p['n']).replace(' — ', ' ').split())

    def z_keywords(self, p):
        if p['token']:
            return frozenset()
        from common import oracle
        return frozenset(oracle(p['n']).splitlines()[0].replace(',', ' ').split())

    def z_ready(self, p):
        return (self.ready(p) or 'Haste' in self.z_keywords(p)
                or bool(p.get('haste')))

    def z_attack_copies(self, p):
        extra = self.z_count('Isshin, Two Heavens as One')
        extra += sum(q['n'] == 'Windcrag Siege' and q.get('mode') == 'Mardu'
                     for q in self.board)
        return self.z_trigger_count(p) + extra

    def z_declare(self, assignments):
        """Declare attackers and resolve the supported attack triggers.

        assignments is a sequence of (permanent, defending opponent index).
        Tokens entering attacking do not cause attack triggers.
        """
        attackers = [p for p, _ in assignments]
        if len({p['id'] for p in attackers}) != len(attackers):
            raise ValueError('Duplicate attacker')
        if any(p not in self.board or not p['cre'] or p['tap'] or not self.z_ready(p)
               or i not in range(3) or self.hp[i] <= 0 for p, i in assignments):
            raise ValueError('Illegal attack declaration')
        unsupported = {'Firebender Ascension', 'Mardu Siegebreaker',
                       'Redoubled Stormsinger', 'Hammers of Moradin',
                       'Hero of Bladehold', 'Myrel, Shield of Argive',
                       "Caesar, Legion's Emperor", 'Endless Foot Assault',
                       "Dollmaker's Shop // Porcelain Gallery"}
        if any(p['n'] in unsupported for p in self.board):
            raise NotImplementedError('Attack trigger requires additional integration')
        for p, i in assignments:
            p['attacking'] = True
            p['defender'] = i
            if 'Vigilance' not in self.z_keywords(p) and not p.get('vigilance'):
                p['tap'] = True
        if not attackers:
            return
        living = [i for i, hp in enumerate(self.hp) if hp > 0]
        for p in list(self.board):
            n = p['n']
            copies = self.z_attack_copies(p)
            if p in attackers and n in ('Zurgo Stormrender', 'Stadium Headliner', 'Voice of Victory'):
                for _ in range(copies):
                    for q in self.z_create(SPECS['Warrior'], 2 if n == 'Voice of Victory' else 1):
                        q['defender'] = p['defender']
            elif n == 'Adeline, Resplendent Cathar':
                for _ in range(copies):
                    for i in living:
                        for q in self.z_create(SPECS['Human']):
                            q['defender'] = i
            elif n == 'Ainok Strike Leader' and any(
                    a is p or a['n'] == 'Zurgo Stormrender' for a in attackers):
                for _ in range(copies):
                    for i in living:
                        for q in self.z_create(SPECS['Goblin']):
                            q['defender'] = i
            elif n == 'Anim Pakal, Thousandth Moon' and any(
                    'Gnome' not in self.z_types(a) for a in attackers):
                for _ in range(copies):
                    p['counters'] += 1
                    for q in self.z_create(SPECS['Gnome'], p['counters']):
                        q['defender'] = assignments[0][1]
            elif p in attackers and n == 'Arabella, Abandoned Doll':
                amount = sum(self.effective_power(q) <= 2 for q in self.board if q['cre'])
                for _ in range(copies):
                    self.z_loss(amount)
                    self.life += amount
