"""Combat-aware Gandalf policy. Uses only visible state and known card text."""
from .playable import GandalfPilot, ADVENTURES
from .rules import GANDALF, spell_type
from .spell_policy import COUNTERS, REMOVAL

ENGINES = {"Archmage Emeritus", "Archmage of Runes", "Jeskai Ascendancy",
           "Veyran, Voice of Duality", "Storm-Kiln Artist", "Azami, Lady of Scrolls",
           "Niv-Mizzet, Parun", "Jori En, Ruin Diver"}
RAMP = {"Sol Ring", "Arcane Signet", "Izzet Signet", "Fellwar Stone",
        "Talisman of Conviction", "Talisman of Creativity", "Talisman of Progress",
        "Relic of Legends"}
PAYOFF = {"Balmor, Battlemage Captain", "Adeliz, the Cinder Wind",
          "Gandalf, Goblins' Bane", "Veyran, Voice of Duality",
          "Harmonic Prodigy", "Roaming Throne"}


class StrategicPilot(GandalfPilot):
    def spell_priority(self, plan):
        k = plan.card
        score = plan.score
        # Free spells save mana, but a cheap spell can still be the better play.
        score += min(6, int(self.data[k]["cmc"])) * .65
        if k in ("Stock Up", "Distant Melody", "Harmonized Crescendo", "Frantic Search"):
            score += 2 if len(self.hand) <= 4 else 0
        if k in ("Blasphemous Act", "Raise the Palisade", "Urza's Ruinous Blast"):
            # Account for our own board and avoid wiping our engine for little gain.
            score -= max(0, len(self.units(0))-1) * .75
        if k == "Flame of Anor":
            score += 1 if len(plan.modes) == 2 else 0
        return score

    def free_candidates(self, extra_legend=0):
        limit = 2 * (self.wizard_count(legendary=True) + extra_legend)
        out = []
        for k in self.hand:
            if k in COUNTERS or k == "Deflecting Swat":
                continue
            name = ADVENTURES[k][0] if k in ADVENTURES else k
            value = ADVENTURES[k][1] if k in ADVENTURES else self.data[k]["cmc"]
            typ = set(spell_type(self.data[name]).split())
            if value > limit or not typ & {"Instant", "Sorcery"}:
                continue
            plan = self.plan_spell(name)
            if plan and plan.score > 0:
                out.append((self.spell_priority(plan), k, name))
        return out

    def reserve_for_combat(self):
        if getattr(self, "window", "") != "precombat":
            return None
        if not any(self.permanent_name(p) == GANDALF for p in self.pieces(0)):
            return None
        options = self.free_candidates()
        return max(options, default=(0, None, None))[1]

    def choose_free_spell(self, legal, limit):
        if getattr(self, "policy", None):
            return self.policy(legal, limit)
        plans = [p for k in legal if (p := self.plan_spell(k)) and p.score > 0]
        return max(plans, key=lambda p: (self.spell_priority(p), p.card)).card if plans else None

    def defer_adventure(self, front):
        return front == self.reserve_for_combat()

    def permanent_score(self, k):
        if k == GANDALF:
            # Gandalf itself increases the future combat limit after resolving.
            options = self.free_candidates(extra_legend=1)
            tax = 2 * self.command_casts
            best = max((s for s, _, _ in options), default=0)
            return 9 + min(7, best * .65) - min(4, tax * .5)
        if k in RAMP:
            return 16 if len(self.own_lands()) < 5 else 6
        if k in ENGINES:
            return 15 if len(self.hand) <= 5 else 13
        if k in PAYOFF:
            return 11 + min(3, sum(self.has_type(p, "Wizard") for p in self.units(0)) * .5)
        return super().permanent_score(k)

    def hold_spell(self, k):
        if super().hold_spell(k) or k == self.reserve_for_combat():
            return True
        if k in REMOVAL:
            plan = self.plan_spell(k)
            return not plan or not any(getattr(p, "commander", False) or p.power >= 5
                                       for p in plan.targets)
        return False

    def queue_all_cast_triggers(self, key, plan=None):
        start = len(self.pending_gandalf)
        super().queue_all_cast_triggers(key, plan)
        # All entries here were triggered by this cast. Last on the stack resolves first.
        priority = {"Alania, Divergent Storm": 0, "Double Vision": 0,
                    "Thousand-Year Storm": 0, "Gale, Waterdeep Prodigy": 0,
                    "Archmage Emeritus": 3, "Archmage of Runes": 3,
                    "Niv-Mizzet, Parun": 3, "Storm-Kiln Artist": 4,
                    "Jeskai Ascendancy": 2}
        self.pending_gandalf[start:] = sorted(self.pending_gandalf[start:],
            key=lambda trigger: priority.get(trigger.label, 1))

    def answer(self, i, kind, why):
        if i != 0 or kind != "remove":
            return super().answer(i, kind, why)
        # The Lab supplies the selected attacker to targeted() after answer().
        options = [k for k in self.hand if k in REMOVAL and self.can_pay(
            self.data[k]["mana_cost"], card=k, reduction=self.spell_reduction(k))]
        if not options:
            return False
        k = min(options, key=lambda n: (self.data[n]["cmc"], n))
        cost = self.data[k]["mana_cost"]
        if not self.pay_cost(cost, card=k, reduction=self.spell_reduction(k)):
            return False
        self.hand.remove(k)
        self.cast_log.append(k)
        self.note("cast", card=k, free=False, cost=cost, reason="response:" + why)
        self.queue_all_cast_triggers(k)
        self.resolve_gandalf_triggers()
        self.graveyard.append(k)
        self.note("answer", player=0, kind=kind, reason=why, card=k)
        self.sync_mana_count()
        return True

    def can_spend(self, i, cost):
        # The Lab opens its reaction window with a generic two-mana check.
        # A one-mana answer may be playable even when two mana are unavailable.
        if i == 0 and cost == 2:
            if super().can_spend(i, cost):
                return True
            return any(self.can_pay(self.data[k]["mana_cost"], card=k, reduction=self.spell_reduction(k))
                       for k in self.hand if k in COUNTERS | REMOVAL)
        return super().can_spend(i, cost)
