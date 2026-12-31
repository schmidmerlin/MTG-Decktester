"""Deck-specific decisions for Wizardcycling and Gifts Ungiven."""
from itertools import combinations

from .rules import spell_type
from .spell_policy import Plan, COUNTERS


RECOVERY = {"Mizzix's Mastery", "Flashback", "Mnemonic Deluge", "Surge to Victory"}


class CardDecisionPolicy:
    def step_through_plan(self):
        targets = [p for p in self.units() if self.legal(p, "bounce", 0)]
        if len(targets) < 2:
            return None
        # Returning an opposing permanent is usually beneficial. Protecting an
        # endangered friendly creature is a separate decision in the pilot.
        targets.sort(key=lambda p: (self.owner(p) != 0,
                                    self.value(p) if self.owner(p) != 0 else -self.value(p)),
                     reverse=True)
        selected = tuple(targets[:2])
        score = sum(self.value(p) if self.owner(p) != 0 else -self.value(p)
                    for p in selected)
        return Plan("Step Through", targets=selected, score=score) if score > 0 else None

    def plan_spell(self, key, stack_spell=None):
        if key == "Step Through":
            return self.step_through_plan()
        return super().plan_spell(key, stack_spell)

    def cycle_step_through(self):
        if (self.phase != "main" or self.active != 0 or "Step Through" not in self.hand
                or not self.can_pay("{2}")):
            return False
        if self.step_through_plan():
            return False
        wizards = [k for k in self.library
                   if {"Creature", "Wizard"} <= set(spell_type(self.data[k]).split())]
        if not wizards:
            return False
        # A playable Wizard in hand already develops the board without spending
        # two extra mana on the search.
        if any({"Creature", "Wizard"} <= set(spell_type(self.data[k]).split())
               and self.can_pay(self.data[k].get("mana_cost", ""), card=k)
               for k in self.hand if k != "Step Through"):
            return False
        # Preserve a relevant answer for the next opponent turn.
        for k in self.hand:
            if k in COUNTERS and self.can_pay(self.data[k].get("mana_cost", ""), card=k):
                if not self.can_pay("{2}" + self.data[k].get("mana_cost", ""), card=k):
                    return False
        # Prefer an immediately useful non-Wizard play over a slow search.
        for k in self.hand:
            if k == "Step Through" or k in COUNTERS or self.is_land_option(k):
                continue
            typ = set(spell_type(self.data[k]).split())
            if "Creature" not in typ and typ & {"Instant", "Sorcery"}:
                plan = self.plan_spell(k)
                if plan and plan.score >= 7 and self.can_pay(self.data[k].get("mana_cost", ""), card=k):
                    return False
        if not self.pay_cost("{2}"):
            return False
        self.hand.remove("Step Through")
        self.graveyard.append("Step Through")
        self.note("wizardcycling", card="Step Through")
        self.tutor(lambda k: {"Creature", "Wizard"} <= set(spell_type(self.data[k]).split()), "hand")
        return True

    def use_utility(self):
        super().use_utility()
        self.cycle_step_through()

    def gift_hand_value(self, key):
        value = float(self.tutor_score(key))
        if key in RECOVERY:
            value = max(value, 4)
        return value

    def gift_grave_value(self, key, hand, grave):
        typ = set(spell_type(self.data[key]).split())
        instant_sorcery = bool(typ & {"Instant", "Sorcery"})
        text = self.data[key].get("oracle_text", "")
        intrinsic = any(line.startswith(("Flashback {", "Escape", "Jump-start", "Retrace"))
                        for line in text.splitlines())
        value = self.gift_hand_value(key)
        if intrinsic:
            return value * .65
        if instant_sorcery and any(k in RECOVERY for k in hand if k != key):
            return value * .65
        return 0

    def gift_split(self, pile):
        # The targeted opponent chooses two cards for the graveyard. Model the
        # choice that leaves us the least combined value.
        pile = tuple(pile)
        choices = []
        for grave in combinations(pile, min(2, len(pile))):
            hand = tuple(k for k in pile if k not in grave)
            value = sum(self.gift_hand_value(k) for k in hand)
            value += sum(self.gift_grave_value(k, hand, grave) for k in grave)
            choices.append((value, tuple(sorted(hand)), tuple(sorted(grave))))
        return min(choices) if choices else (0, (), ())

    def gift_pile(self):
        distinct = sorted(set(self.library))
        # Limit the combinatorial search while retaining recovery cards.
        ranked = sorted(distinct, key=lambda k: (-self.gift_hand_value(k), k))
        shortlist = list(dict.fromkeys(ranked[:10] + [k for k in ranked if k in RECOVERY]))
        if not shortlist:
            return ()
        piles = (p for size in range(1, min(4, len(shortlist)) + 1)
                 for p in combinations(shortlist, size))
        return max(piles, key=lambda p: (self.gift_split(p)[0], len(p), tuple(sorted(p))))

    def resolve_spell(self, key, plan):
        if key == "Step Through":
            for p in plan.targets:
                if p.kind == "unit" and self.legal(p, "bounce", 0):
                    self.remove(p, "bounce", key, 0)
            return
        if key != "Gifts Ungiven":
            return super().resolve_spell(key, plan)
        pile = self.gift_pile()
        _, hand, grave = self.gift_split(pile)
        for k in pile:
            self.library.remove(k)
        self.r.shuffle(self.library)
        for k in hand:
            self.hand.append(k)
            self.note("access", card=k, source=key, source_kind="tutor")
        self.graveyard.extend(grave)
        self.note("gifts_pile", pile=list(pile), hand=list(hand), grave=list(grave))
