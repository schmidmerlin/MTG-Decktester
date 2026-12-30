"""Gandalf combat and casting decisions. Uses the Lab battlefield and events.

The host supplies payment, zone movement, spell resolution and target selection.
A permission is consumed during resolution, never when the trigger is queued.
"""
from dataclasses import dataclass
import re

GANDALF = "Gandalf, Party Guest"


def mana_value(card):
    return int(card["cmc"])


def spell_face(card):
    return card.get("card_faces", [card])[0]


def spell_type(card):
    return spell_face(card)["type_line"]


def cost_symbols(cost):
    return re.findall(r"\{([^}]+)\}", cost or "")


def free_cost(card, *, x=0, additional=(), alternative=False):
    """Free mana cost cannot be combined with another alternative cost."""
    if alternative or x != 0:
        raise ValueError("Free casting requires X=0 and no alternative cost")
    return tuple(additional)


@dataclass
class Pending:
    label: str
    resolve: object
    kind: str = "ability"
    copyable: bool = True


class GandalfRules:
    """Mixin for a Lab pilot. The host implements choose_free_spell/cast_from_hand."""

    def init_gandalf_rules(self):
        self.pending_gandalf = []
        self.resolving_gandalf = False

    def has_type(self, piece, subtype):
        data = self.permanent_data(piece)
        return (subtype in data.get("type_line", "").replace("—", " ").split()
                or (self.permanent_name(piece) == "Roaming Throne"
                    and subtype == getattr(piece, "chosen_type", None))
                or subtype in getattr(piece, "extra_types", ()))

    def is_legendary_wizard(self, piece):
        data = self.permanent_data(piece)
        return ("Legendary" in data.get("type_line", "").split()
                and self.has_type(piece, "Wizard"))

    def wizard_count(self, legendary=False):
        return sum(self.is_legendary_wizard(p) if legendary else self.has_type(p, "Wizard")
                   for p in self.pieces(0))

    def trigger_copies(self, source, *, cast_event=False, copied=False):
        """Additional-trigger effects are additive, and exclude themselves."""
        count = 1
        for p in self.pieces(0):
            n = self.permanent_name(p)
            if n == "Harmonic Prodigy" and p is not source:
                count += int(self.has_type(source, "Wizard") or self.has_type(source, "Shaman"))
            if n == "Roaming Throne" and p is not source:
                chosen = getattr(p, "chosen_type", None)
                count += int(bool(chosen) and self.has_type(source, chosen))
            if n == "Veyran, Voice of Duality" and (cast_event or copied):
                count += 1
        return count

    def queue_gandalf_combat(self, active):
        if active != 0:
            return
        for p in self.pieces(0):
            if self.permanent_name(p) != GANDALF:
                continue
            for _ in range(self.trigger_copies(p)):
                self.pending_gandalf.append(Pending(GANDALF, self.resolve_gandalf))
                self.note("gandalf_trigger", source=p.uid)

    def resolve_gandalf(self):
        # Count at resolution. The source need not still be present.
        limit = 2 * self.wizard_count(legendary=True)
        legal = [k for k in self.hand
                 if set(spell_type(self.card_data(k)).split()) & {"Instant", "Sorcery"}
                 and mana_value(self.card_data(k)) <= limit]
        chosen = self.choose_free_spell(legal, limit)
        self.note("gandalf_resolve", limit=limit, chosen=chosen)
        if chosen is None:
            return
        if chosen not in legal:
            raise ValueError("Pilot selected an ineligible Gandalf spell")
        # The host checks targets, mandatory costs, and casting legality.
        self.cast_from_hand(chosen, free=True)

    def resolve_gandalf_triggers(self):
        if self.resolving_gandalf:
            return
        self.resolving_gandalf = True
        try:
            while self.pending_gandalf:
                self.pending_gandalf.pop().resolve()
        finally:
            self.resolving_gandalf = False

    def activate_gogo(self, source, target, x):
        """Activate Gogo against an ability already on this fixture's stack."""
        if (self.permanent_name(source) != "Gogo, Master of Mimicry"
                or self.owner(source) != 0 or source.tapped or x <= 0
                or target not in self.pending_gandalf or target.kind != "ability"
                or not target.copyable or target.label == "Gogo activation"
                or len(self.mana_pool) < 2 * x):
            return False
        if source.entered >= self.players[0].turns and "haste" not in source.traits:
            return False
        del self.mana_pool[:2 * x]
        source.tapped = True
        def resolve():
            if any(p is target for p in self.pending_gandalf):
                for _ in range(x):
                    self.pending_gandalf.append(Pending(target.label, target.resolve))
        self.pending_gandalf.append(Pending("Gogo activation", resolve, copyable=False))
        self.note("gogo_activate", x=x, target=target.label)
        return True

    def choose_free_spell(self, legal, limit):
        return None
