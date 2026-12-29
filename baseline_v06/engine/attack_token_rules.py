"""Reusable attack/token event primitives.

These functions calculate effects from an explicit battlefield snapshot. The
caller owns the stack, target selection, combat assignments and zone changes.
They do not simulate a complete game or replace a validated pilot adapter.
"""
from dataclasses import dataclass
from collections import Counter


@dataclass(frozen=True)
class Permanent:
    name: str
    types: frozenset = frozenset()
    subtypes: frozenset = frozenset()
    colors: frozenset = frozenset()
    power: int = 0
    token: bool = False
    attacking: bool = False
    tapped: bool = False
    counters: int = 0
    uid: int = 0


@dataclass(frozen=True)
class Trigger:
    source: str
    effect: str
    amount: int = 1
    targets: tuple = ()


def count_name(board, name):
    return sum(p.name == name for p in board)


def trigger_copies(source, board, *, attack=False):
    """Additional triggers stack additively, using source power at trigger time."""
    n = 1
    if 'Creature' in source.types and source.power <= 2:
        n += count_name(board, 'Delney, Streetwise Lookout')
    if attack:
        n += count_name(board, 'Isshin, Two Heavens as One')
        n += count_name(board, 'Windcrag Siege:Mardu')
    return n


def token_multiplier(board):
    return 2 ** (count_name(board, 'Mondrak, Glory Dominus') +
                 count_name(board, 'Elspeth, Storm Slayer'))


def attack_triggers(attackers, board, opponents, *, first_attacks=None):
    """Return triggers from declared attackers; created attacking tokens do not trigger."""
    out = []
    for p in attackers:
        def add(effect, amount=1, targets=()):
            out.extend(Trigger(p.name, effect, amount, targets)
                       for _ in range(trigger_copies(p, board, attack=True)))
        if p.name in ('Zurgo Stormrender', 'Stadium Headliner', 'Voice of Victory'):
            add('mobilize', 2 if p.name == 'Voice of Victory' else 1)
        if p.name == 'Arabella, Abandoned Doll':
            add('arabella')
        if p.name == 'Hero of Bladehold':
            add('battle_cry')
            add('hero_soldiers', 2)
        if p.name == 'Aurelia, the Warleader' and first_attacks is not None and p.uid in first_attacks:
            add('aurelia')
        if p.name == 'Hammers of Moradin':
            add('tap_defenders', targets=tuple(opponents))
            add('myriad', targets=tuple(opponents))
        if p.name == 'Myrel, Shield of Argive':
            add('myrel')
        if p.name == 'Mardu Siegebreaker':
            add('siegebreaker', targets=tuple(opponents))
        if p.name == 'Redoubled Stormsinger':
            add('stormsinger')
    # These trigger on any qualifying attack, once per declaration.
    for p in board:
        copies = trigger_copies(p, board, attack=True)
        if p.name == 'Anim Pakal, Thousandth Moon' and any('Gnome' not in a.subtypes for a in attackers):
            out.extend(Trigger(p.name, 'anim') for _ in range(copies))
        if p.name == 'Adeline, Resplendent Cathar' and attackers:
            out.extend(Trigger(p.name, 'adeline', targets=tuple(opponents)) for _ in range(copies))
        if p.name == "Dollmaker's Shop" and any('Toy' not in a.subtypes for a in attackers):
            # Room ability is triggered by attacking each player; caller must
            # call this per defending player for multiple distinct opponents.
            out.extend(Trigger(p.name, 'toy') for _ in range(copies))
    return out


def token_departure_triggers(permanent, board, *, was_attacking):
    if not permanent.token or 'Creature' not in permanent.types:
        return []
    return [Trigger('Zurgo Stormrender', 'draw' if was_attacking else 'opponents_lose_life')
            for z in board if z.name == 'Zurgo Stormrender'
            for _ in range(trigger_copies(z, board))]


def death_triggers(permanent, board_before, *, destination='graveyard', controller=0):
    """A death is a battlefield-to-graveyard move, including tokens."""
    if destination != 'graveyard' or 'Creature' not in permanent.types:
        return []
    out = []
    for p in board_before:
        if p.uid == permanent.uid:
            continue
        if p.name == 'Elas il-Kor, Sadistic Pilgrim' and controller == 0:
            out.extend(Trigger(p.name, 'opponents_lose_life') for _ in range(trigger_copies(p, board_before)))
        if p.name == 'Pitiless Plunderer' and controller == 0:
            out.extend(Trigger(p.name, 'treasure') for _ in range(trigger_copies(p, board_before)))
        if p.name == 'Sephiroth, Fabled SOLDIER':
            out.extend(Trigger(p.name, 'sephiroth_drain') for _ in range(trigger_copies(p, board_before)))
    # Mayhem Devil triggers on sacrifices, not on every death.
    return out


def sacrifice_triggers(permanent, board):
    return [Trigger(p.name, 'ping') for p in board if p.name == 'Mayhem Devil'
            for _ in range(trigger_copies(p, board))]


def enter_triggers(permanent, board):
    out = []
    for p in board:
        copies = trigger_copies(p, board)
        if p.name == 'Purphoros, God of the Forge' and 'Creature' in permanent.types and p.uid != permanent.uid:
            out.extend(Trigger(p.name, 'each_opponent_damage', 2) for _ in range(copies))
        if p.name == 'General Kreat, the Boltbringer' and 'Creature' in permanent.types and p.uid != permanent.uid:
            out.extend(Trigger(p.name, 'each_opponent_damage') for _ in range(copies))
        if p.name == "Warleader's Call" and 'Creature' in permanent.types:
            out.append(Trigger(p.name, 'each_opponent_damage'))
        if p.name == 'Elas il-Kor, Sadistic Pilgrim' and 'Creature' in permanent.types and p.uid != permanent.uid:
            out.extend(Trigger(p.name, 'gain_life') for _ in range(copies))
    return out


def sacrifice_cost_legal(cost, chosen, source_uid=None):
    """Check distinct controlled permanents for common sacrifice costs."""
    if len({p.uid for p in chosen}) != len(chosen):
        return False
    if cost == 'another_creature':
        return len(chosen) == 1 and chosen[0].uid != source_uid and 'Creature' in chosen[0].types
    if cost == 'creature':
        return len(chosen) == 1 and 'Creature' in chosen[0].types
    if cost == 'two_other_artifacts_or_creatures':
        return len(chosen) == 2 and all(p.uid != source_uid and
                bool(p.types & {'Artifact', 'Creature'}) for p in chosen)
    raise ValueError(cost)
