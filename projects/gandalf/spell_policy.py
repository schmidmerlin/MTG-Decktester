"""Casting choices for the diagnostic pilot. Targets are chosen before payment."""
from dataclasses import dataclass
from itertools import combinations
from .rules import spell_type

@dataclass(frozen=True)
class Plan:
    card: str
    modes: tuple = ()
    targets: tuple = ()
    discard: str | None = None
    x: int = 0
    score: float = 0

COUNTERS = {"An Offer You Can't Refuse", "Arcane Denial", "Mana Drain", "Mana Sculpt", "Swan Song",
            "Counterspell", "Dovin's Veto"}
REMOVAL = {"Path to Exile", "Swords to Plowshares"}


class SpellPolicy:
    """Host provides hand, card_data, units, owner, legal and value."""
    def free_plan(self, card, *, stack_spell=None):
        d = self.card_data(card)
        if not {"Instant", "Sorcery"} & set(spell_type(d).split()):
            return None
        if "Legendary" in spell_type(d).split():
            if not any("Legendary" in self.permanent_data(p).get("type_line", "").split()
                       and p.kind in ("unit", "walker") for p in self.pieces(0)):
                return None
        discard = None
        if card in ("Big Score", "Unexpected Windfall"):
            options = [k for k in self.hand if k != card]
            if not options:
                return None
            discard = min(options, key=lambda k: (self.discard_value(k), k))
        if card == "Urza's Ruinous Blast":
            return Plan(card, score=5)
        if card in COUNTERS:
            if stack_spell is None:
                return None
            types = set(stack_spell.get("types", ()))
            if card in ("An Offer You Can't Refuse", "Dovin's Veto") and "Creature" in types:
                return None
            if card == "Swan Song" and not types & {"Enchantment", "Instant", "Sorcery"}:
                return None
            return Plan(card, targets=(stack_spell,), score=4)
        if card in REMOVAL:
            targets = [p for p in self.units() if self.owner(p) != 0 and self.legal(p, "exile", 0)]
            if not targets:
                return None
            target = max(targets, key=self.value)
            return Plan(card, targets=(target,), score=self.value(target) * .6)
        if card == "Flame of Anor":
            return self.flame_plan(card)
        if card == "Jeskai Revelation":
            targets = [p for p in self.pieces() if self.owner(p) != 0 and self.legal(p, "bounce", 0)]
            target = max(targets, key=self.value) if targets else None
            return Plan(card, targets=(target,) if target else (), score=9)
        if card in ("Big Score", "Unexpected Windfall"):
            return Plan(card, discard=discard, score=5)
        if card in ("Frantic Search", "Stock Up", "Distant Melody", "Harmonized Crescendo",
                    "Valakut Awakening", "Sea Gate Restoration", "Jeska's Will"):
            return Plan(card, score=3 + min(4, len(self.hand) / 2))
        if card == "Blasphemous Act":
            enemy = sum(self.value(p) for p in self.units() if self.owner(p) != 0)
            own = sum(self.value(p) for p in self.units(0))
            return Plan(card, score=enemy / 3 - own) if enemy > own else None
        return None

    def discard_value(self, card):
        d = self.card_data(card)
        return -1 if "Land" in spell_type(d) else int(d["cmc"])

    def flame_plan(self, card):
        artifacts = [p for p in self.pieces() if self.owner(p) != 0 and
                     "artifact" in p.card_types and self.legal(p, "destroy", 0)]
        creatures = [p for p in self.units() if self.owner(p) != 0 and self.legal(p, "damage", 0)]
        choices = [(2, "draw", 0)]
        if artifacts:
            p = max(artifacts, key=self.value)
            choices.append((self.value(p) / 2, "artifact", p))
        if creatures:
            p = max(creatures, key=self.value)
            choices.append((min(5, p.tough - p.damage) + self.value(p) / 4
                            if p.tough - p.damage <= 5 else 1, "damage", p))
        n = 2 if self.wizard_count() else 1
        best = max(combinations(choices, min(n, len(choices))), key=lambda g: sum(x[0] for x in g))
        return Plan(card, tuple(x[1] for x in best), tuple(x[2] for x in best), score=sum(x[0] for x in best))

    def choose_free_spell(self, legal, limit):
        plans = [p for k in legal if (p := self.free_plan(k)) is not None]
        if not plans:
            return None
        best = max(plans, key=lambda p: (p.score, -int(self.card_data(p.card)["cmc"]), p.card))
        return best.card if best.score > 0 else None
