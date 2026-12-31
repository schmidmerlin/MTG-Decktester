"""Experimental Gandalf copy and card-selection package."""
import json
from .audit import HERE
from .mentor_experiment import MentorPilot
from .spell_policy import Plan
from .rules import spell_type

COPY_SPELLS = {"Irenicus's Vile Duplication", "Quantum Misalignment"}
CLONES = {"Spark Double", "Sakashima the Impostor"}
NEW = COPY_SPELLS | CLONES | {"Flow State", "Expressive Iteration", "Third Path Iconoclast", "Monastery Mentor"}


class ThroughputPilot(MentorPilot):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.data.update(json.loads((HERE / "throughput_oracle.json").read_text()))

    def copy_options(self, exclude=None):
        return [p for p in self.units(0) if p is not exclude
                and self.permanent_name(p) in self.data
                and "Creature" in spell_type(self.permanent_data(p)).split()]

    def copy_value(self, p):
        name = self.permanent_name(p)
        return (8 if self.is_legendary_wizard(p) else 0) + (
            6 if name == "Gandalf, Party Guest" else 0) + self.value(p) / 4

    def permanent_score(self, key):
        if key in CLONES:
            return 16 if self.copy_options() else 2
        if key == "Third Path Iconoclast":
            return 16 if self.development_stage() != "finish" else 12
        return super().permanent_score(key)

    def plan_spell(self, key, stack_spell=None):
        if key in COPY_SPELLS:
            opts = [p for p in self.copy_options() if self.legal(p, "copy", 0)]
            if not opts:
                return None
            p = max(opts, key=self.copy_value)
            return Plan(key, targets=(p,), score=5 + self.copy_value(p) / 2)
        if key in ("Flow State", "Expressive Iteration"):
            return Plan(key, score=6 if key == "Flow State" else 5)
        return super().plan_spell(key, stack_spell)

    def copy_creature(self, target, *, flying=False):
        if self.owner(target) != 0:
            return None
        name = self.permanent_name(target)
        p = self.put(name, token=True)
        p.copy_nonlegendary = True
        if flying:
            p.base_traits = tuple(set(p.base_traits) | {"flying"})
        self.on_enter(p)
        self.refresh_stats()
        return p

    def on_enter(self, p):
        original = self.labels.get(p.uid)
        if original in CLONES and not getattr(p, "copy_name", None):
            options = self.copy_options(exclude=p)
            if original == "Sakashima the Impostor":
                options += [q for q in self.units() if self.owner(q) != 0]
            if options:
                target = max(options, key=self.copy_value)
                target_name = self.permanent_name(target)
                if target_name not in self.data:
                    # Opponent profiles expose characteristics, not full card text.
                    target_name = "@opponent-copy-" + str(target.uid)
                    types = " ".join(getattr(target, "extra_types", ()))
                    self.data[target_name] = dict(name=target_name, type_line="Creature" +
                        (" — " + types if types else ""), power=str(target.base_power or target.power),
                        toughness=str(target.base_tough or target.tough), keywords=list(target.traits),
                        mana_cost="", cmc=0)
                p.copy_name = target_name
                p.copy_nonlegendary = original == "Spark Double"
                d = self.data[target_name] if target_name.startswith("@opponent-copy-") else self.permanent_data(target)
                p.base_power = int(d.get("power", 0))
                p.base_tough = int(d.get("toughness", 0))
                p.base_traits = target.base_traits or target.traits
                p.card_types = set(target.card_types)
                if original == "Spark Double":
                    p.plus_counters = 1
                self.refresh_stats()
        super().on_enter(p)

    def activate_sakashima(self, p):
        if (self.owner(p) != 0 or self.labels.get(p.uid) != "Sakashima the Impostor"
                or not getattr(p, "copy_name", None) or not self.can_pay("{2}{U}{U}")):
            return False
        if not self.pay_cost("{2}{U}{U}"):
            return False
        if not hasattr(self, "sakashima_returns"):
            self.sakashima_returns = []
        self.sakashima_returns.append(p)
        self.note("activate", card="Sakashima the Impostor", ability="return at next end step")
        return True

    def use_utility(self):
        super().use_utility()
        # Reuse an ETB copy only when it provides value and mana is available.
        for p in list(self.pieces(0)):
            if (self.labels.get(p.uid) == "Sakashima the Impostor"
                    and self.permanent_name(p) == "Spellseeker"
                    and len(self.hand) < 4 and self.can_pay("{2}{U}{U}")):
                self.activate_sakashima(p)

    def end_copy_effects(self):
        super().end_copy_effects()
        for p in getattr(self, "sakashima_returns", []):
            if self.owner(p) == 0:
                self.remove(p, "bounce", "Sakashima return", 0)
        self.sakashima_returns = []

    def permanent_data(self, p):
        d = super().permanent_data(p)
        if getattr(p, "copy_name", None) and self.labels.get(p.uid) == "Sakashima the Impostor":
            return dict(d, name="Sakashima the Impostor", type_line=(d.get("type_line", "")
                if "Legendary" in d.get("type_line", "").split() else "Legendary " + d.get("type_line", "")))
        return d

    def cast_from_hand(self, key, **kwargs):
        hand_cast = key in self.hand and kwargs.get("origin", "hand") == "hand"
        start = len(self.pending_gandalf)
        ok = super().cast_from_hand(key, **kwargs)
        if ok and key == "Quantum Misalignment" and hand_cast:
            spell = next((s for s in self.pending_gandalf[start:] if s.label == key and s.kind == "spell"), None)
            if spell:
                old = spell.resolve
                def rebound():
                    old()
                    success = next((e.get("success") for e in reversed(self.log)
                                    if e["event"] == "resolution" and e.get("card") == key), False)
                    if success and key in self.graveyard:
                        self.graveyard.remove(key)
                        self.exile.append(key)
                        self.rebound.append(key)
                spell.resolve = rebound
        return ok

    def resolve_spell(self, key, plan):
        if key in COPY_SPELLS:
            target = plan.targets[0]
            if self.owner(target) == 0 and self.legal(target, "copy", 0):
                self.copy_creature(target, flying=key == "Irenicus's Vile Duplication")
            return
        if key in ("Flow State", "Expressive Iteration"):
            cards = [self.library.pop() for _ in range(min(3, len(self.library)))]
            if not cards:
                return
            ordered = sorted(cards, key=lambda k: (self.tutor_score(k), -self.data[k]["cmc"]), reverse=True)
            count = 1
            if key == "Flow State":
                types = {t for k in self.graveyard for t in spell_type(self.data[k]).split()}
                count = min(len(cards), 2 if {"Instant", "Sorcery"} <= types else 1)
            chosen = ordered[:count]
            self.hand.extend(chosen)
            for k in chosen:
                self.note("access", card=k, source=key, source_kind="selection")
            rest = ordered[count:]
            if key == "Expressive Iteration" and rest:
                ex = rest.pop(0)
                self.exile.append(ex)
                self.playable_exile.append(ex)
            self.library[0:0] = rest
            return
        return super().resolve_spell(key, plan)

    def queue_all_cast_triggers(self, key, plan=None):
        sources = list(self.pieces(0)) if "Creature" not in spell_type(self.data[key]).split() else []
        super().queue_all_cast_triggers(key, plan)
        for p in sources:
            if self.permanent_name(p) == "Third Path Iconoclast":
                def soldier():
                    q = self.make_token("Soldier", 1, 1)
                    q.card_types = {"creature", "artifact"}
                self.queue_ability(p, "Third Path Iconoclast", soldier, cast_event=True)
