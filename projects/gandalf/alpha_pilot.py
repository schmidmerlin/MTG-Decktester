"""Additional deck-specific paths for the frozen Alpha swap pool."""
import json
from .audit import HERE
from .throughput_loop_policy import LoopSafePilot
from .spell_policy import Plan
from .rules import spell_type

class AlphaPilot(LoopSafePilot):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.data.update(json.loads((HERE / "alpha/oracle_extension.json").read_text()))
        self._alpha_overload = None

    def permanent_score(self, key):
        if key == "Murmuring Mystic":
            return 15 if self.development_stage() != "finish" else 12
        return super().permanent_score(key)

    def queue_all_cast_triggers(self, key, plan=None):
        sources = [p for p in self.pieces(0) if self.permanent_name(p) == "Murmuring Mystic"]
        super().queue_all_cast_triggers(key, plan)
        if {"Instant", "Sorcery"} & set(spell_type(self.data[key]).split()):
            for p in sources:
                self.queue_ability(p, "Murmuring Mystic",
                    lambda: self.make_token("Bird Illusion", 1, 1, ("flying",)), cast_event=True)

    def cast_from_hand(self, key, *, free=False, **kwargs):
        costs = {"Cyclonic Rift": "{6}{U}", "Winds of Abandon": "{4}{W}{W}"}
        if key not in costs:
            return super().cast_from_hand(key, free=free, **kwargs)
        old = self._alpha_overload
        self._alpha_overload = None
        original = self.data[key]["mana_cost"]
        enemies = [p for p in self.pieces() if self.owner(p) != 0 and
                   (p.kind != "land" if key == "Cyclonic Rift" else p.kind == "unit")]
        if not free and len(enemies) >= 2 and self.can_pay(costs[key], card=key):
            self._alpha_overload = key
            self.data[key] = dict(self.data[key], mana_cost=costs[key])
        try:
            return super().cast_from_hand(key, free=free, **kwargs)
        finally:
            self.data[key] = dict(self.data[key], mana_cost=original)
            self._alpha_overload = old

    def plan_spell(self, key, stack_spell=None):
        if key in ("Cyclonic Rift", "Winds of Abandon"):
            if self._alpha_overload == key:
                return Plan(key, modes=("overload",), score=9)
            mode = "bounce" if key == "Cyclonic Rift" else "exile"
            targets = [p for p in self.pieces() if self.owner(p) != 0 and
                       (p.kind != "land" if key == "Cyclonic Rift" else p.kind == "unit")
                       and self.legal(p, mode, 0)]
            return Plan(key, targets=(max(targets, key=self.value),), score=5) if targets else None
        if key == "Farewell":
            modes = []
            for typ in ("artifact", "creature", "enchantment"):
                def matches(p):
                    return p.kind == "unit" if typ == "creature" else typ in p.card_types
                own = sum(self.value(p) for p in self.pieces(0) if matches(p))
                other = sum(self.value(p) for p in self.pieces() if self.owner(p) and matches(p))
                if other > own + 2:
                    modes.append(typ)
            return Plan(key, modes=tuple(modes), score=8) if modes else None
        return super().plan_spell(key, stack_spell)

    def resolve_spell(self, key, plan):
        if key in ("Cyclonic Rift", "Winds of Abandon"):
            bounce = key == "Cyclonic Rift"
            mode = "bounce" if bounce else "exile"
            if "overload" in plan.modes:
                targets = [p for p in self.pieces() if self.owner(p) != 0 and
                           (p.kind != "land" if bounce else p.kind == "unit")]
            else:
                targets = [p for p in plan.targets if self.owner(p) != 0
                           and self.legal(p, mode, 0)]
            owners = [self.owner(p) for p in targets]
            for p in targets:
                self.remove(p, mode, key, 0)
            if not bounce:
                # Opponent profiles abstract library contents and basic land choices.
                for i in owners:
                    self.players[i].lands += 1
                    self.note("opponent_basic_search", player=i, tapped=True)
            return
        if key == "Farewell":
            for typ in ("artifact", "creature", "enchantment"):
                if typ not in plan.modes:
                    continue
                targets = [p for p in self.pieces() if
                           (p.kind == "unit" if typ == "creature" else typ in p.card_types)]
                for p in targets:
                    self.remove(p, "exile", key, 0)
            return
        return super().resolve_spell(key, plan)
