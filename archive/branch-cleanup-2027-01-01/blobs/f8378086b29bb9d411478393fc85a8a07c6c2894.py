"""Local tactical planner for the post-damage combat window and main phase two.

This is a decision component. The game adapter must supply legal permanents,
available mana, actual combat status and trigger counts, and execute the chosen
actions. It must replan after every resolved action or opponent response.
"""
from dataclasses import dataclass, replace
from functools import lru_cache


@dataclass(frozen=True)
class Body:
    uid: int
    token: bool
    attacking: bool
    value: float
    temporary: bool = False
    tapped: bool = True
    legendary: bool = False


@dataclass(frozen=True)
class Outlet:
    name: str
    mana: str = ""       # CC, any, or BB
    tap: bool = False    # Phyrexian Tower
    damage: int = 0       # Goblin Bombardment


@dataclass(frozen=True)
class State:
    bodies: tuple
    outlets: tuple
    life: tuple
    phase: str = "combat"  # end of combat, after damage
    mana: str = ""
    cards: int = 0
    zurgo_triggers: int = 1
    mayhem_triggers: int = 0
    death_drain: int = 0
    recon: bool = False
    # Marginal value of mana for an available postcombat play. Mana does not
    # survive the phase boundary; the caller supplies its actual utility.
    mana_need: int = 0


def successors(s):
    alive = [i for i, hp in enumerate(s.life) if hp > 0]
    if not alive: return
    if s.recon and s.phase == "combat":
        for b in s.bodies:
            if b.attacking:
                bodies = tuple(replace(x, attacking=False, tapped=False)
                               if x.uid == b.uid else x for x in s.bodies)
                yield f"recon {b.uid}", replace(s, bodies=bodies)
    for j, outlet in enumerate(s.outlets):
        if outlet.tap and s.phase == "combat":
            # A Tower used here will not untap in the second main phase.
            pass
        for b in s.bodies:
            # This component handles only creature sacrifices. The caller must
            # remove unavailable outlets and illegal bodies before planning.
            bodies = tuple(x for x in s.bodies if x.uid != b.uid)
            draws = s.zurgo_triggers if b.token and b.attacking else 0
            drain = s.death_drain + (s.zurgo_triggers if b.token and not b.attacking else 0)
            outlets = s.outlets[:j] + s.outlets[j+1:] if outlet.tap else s.outlets
            mana = s.mana + outlet.mana
            # Mayhem and Bombardment each deal damage to a chosen target.
            # Enumerate legal opposing targets; self-targets cannot improve
            # this restricted tactical objective.
            packets = s.mayhem_triggers + outlet.damage
            def distribute(left, hp, hits):
                if not left:
                    yield tuple(hp), hits
                    return
                for i, h in enumerate(hp):
                    if h > 0:
                        h2 = list(hp); h2[i] -= 1
                        yield from distribute(left - 1, h2, hits + (i,))
            hp = tuple(h - drain if h > 0 else h for h in s.life)
            for life, targets in distribute(packets, list(hp), ()):
                yield f"sac {b.uid} via {outlet.name} targets={targets}", replace(
                    s, bodies=bodies, outlets=outlets, life=life,
                    mana=mana, cards=s.cards + draws)

    if s.phase == "combat":
        yield "main2", replace(s, phase="main2", mana="",
                               bodies=tuple(replace(b, attacking=False) for b in s.bodies))


def score(s):
    kills = sum(h <= 0 for h in s.life)
    # Diminishing draw value after the hand is stocked. Bodies marked
    # temporary are due to disappear at end step.
    draw_value = min(s.cards, 5) * 2 + max(0, s.cards - 5) * .5
    board = sum(b.value * (.1 if b.temporary else 1) + 
                (.4 if not b.tapped and not b.temporary else 0)
                for b in s.bodies)
    mana_value = min(len(s.mana), s.mana_need) * 1.5 if s.phase == "main2" else 0
    return kills * 1000 + draw_value + board + mana_value


def plan(initial, max_actions=6):
    """Bounded search. Returns actions for the current window only."""
    @lru_cache(None)
    def search(s, depth):
        best = (score(s), ())
        if depth == 0: return best
        for action, nxt in successors(s):
            value, tail = search(nxt, depth - 1)
            candidate = (action,) + tail
            if (value > best[0] + 1e-8 or
                abs(value - best[0]) < 1e-8 and len(candidate) < len(best[1])):
                best = (value, candidate)
        return best
    _, actions = search(initial, max_actions)
    current = []
    for action in actions:
        if action == "main2": break
        current.append(action)
    return tuple(current)
