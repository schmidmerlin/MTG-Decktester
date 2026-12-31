"""Gandalf's development-first decision policy for future pool runs."""
from dataclasses import replace
from .rules import GANDALF, spell_type
from .strategy import RAMP

VALUE = {
    "Stock Up", "Frantic Search", "Distant Melody", "Harmonized Crescendo",
    "Big Score", "Unexpected Windfall", "Jeska's Will", "Sea Gate Restoration",
    "Valakut Awakening", "Brainstorm", "Windfall", "Whirlwind of Thought",
    "Jeskai Revelation", "Path of the Pyromancer", "Smothering Tithe",
}
BOARD_VALUE = {"Multiversal Incursion", "Storm of Souls"}
FINISHERS = {
    "Expropriate", "Call Forth the Tempest", "Aminatou's Augury",
    "Insurrection", "Approach of the Second Sun", "Dragonstorm",
    "Temporal Manipulation", "Time Stretch", "Karn's Temporal Sundering",
    "Capture of Jingzhou", "Nexus of Fate", "Time Warp",
    "Surge to Victory", "Taunt from the Rampart", "Inspired Ultimatum",
}
RECOVERY_TURNS = {"Temporal Manipulation", "Time Stretch", "Karn's Temporal Sundering",
                  "Capture of Jingzhou", "Nexus of Fate", "Time Warp"}
ENGINE_CREATURES = {
    "Archmage Emeritus", "Archmage of Runes", "Storm-Kiln Artist",
    "Azami, Lady of Scrolls", "Jori En, Ruin Diver", "Alania, Divergent Storm",
    "Hermes, Overseer of Elpis", "Vivi Ornitier", "Kitsa, Otterball Elite",
}


class DevelopmentPolicy:
    def can_use_finisher(self, key):
        # Late extra turns can rebuild a depleted board.
        return (self.development_stage() == "finish" or
                (self.players[0].turns >= 8 and key in RECOVERY_TURNS))

    def development_stage(self):
        legends = self.wizard_count(legendary=True)
        wizards = self.wizard_count()
        turn = self.players[0].turns
        if wizards < 2 and turn <= 5:
            return "build"
        if turn < 6 or wizards < 3 or legends < 2:
            return "value"
        return "finish"

    def permanent_score(self, key):
        base = super().permanent_score(key)
        stage = self.development_stage()
        if (key in RAMP and len(self.own_lands()) < 3 and self.land_dropped
                and not any(self.is_land_option(k) for k in self.hand)):
            return max(base, 21)
        if key == GANDALF:
            # Prefer Gandalf when the next combat can actually deploy value.
            if stage == "build" and not self.free_candidates(extra_legend=1):
                return base - 4
            return base + (3 if self.free_candidates(extra_legend=1) else 0)
        typ = set(spell_type(self.data[key]).split())
        if "Creature" in typ and "Wizard" in typ:
            if stage in ("build", "value"):
                return max(base, 17 if "Legendary" in typ else 14) + (2 if key in ENGINE_CREATURES else 0)
            return base + 2
        if key in ("Jeskai Ascendancy", "Thousand-Year Storm") and stage != "finish":
            return max(base, 13)
        return base

    def tutor_score(self, key):
        # Called when a tutor or graveyard choice is actually available.
        base = super().tutor_score(key)
        typ = set(spell_type(self.data[key]).split())
        stage = self.development_stage()
        if stage != "finish" and {"Creature", "Wizard"} <= typ:
            return base + (10 if "Legendary" in typ else 6)
        if stage != "finish" and key in VALUE | ENGINE_CREATURES:
            return base + 5
        return base

    def spell_priority(self, plan):
        score = super().spell_priority(plan)
        stage = self.development_stage()
        if stage != "finish":
            if plan.card in VALUE or (plan.card in BOARD_VALUE and plan.score > 0):
                score += 5 if len(self.hand) <= 5 else 3
            if plan.card in FINISHERS and not self.can_use_finisher(plan.card):
                score -= 12
        return score

    def plan_spell(self, key, stack_spell=None):
        if key == "Multiversal Incursion" and not any(not p.token for p in self.units(0)):
            return None
        plan = super().plan_spell(key, stack_spell)
        if plan is None:
            return None
        stage = self.development_stage()
        if stack_spell is None and stage != "finish" and (
                key in VALUE or (key in BOARD_VALUE and plan.score > 0)):
            return replace(plan, score=plan.score + (4 if len(self.hand) <= 5 else 2))
        return plan

    def hold_spell(self, key):
        if key in FINISHERS and not self.can_use_finisher(key):
            return True
        return super().hold_spell(key)

    def free_candidates(self, extra_legend=0):
        choices = super().free_candidates(extra_legend=extra_legend)
        choices = [c for c in choices if c[1] not in FINISHERS or self.can_use_finisher(c[1])]
        return choices

    def choose_free_spell(self, legal, limit):
        if getattr(self, "policy", None):
            return self.policy(legal, limit)
        choices = []
        for key in legal:
            if key in FINISHERS and not self.can_use_finisher(key):
                continue
            plan = self.plan_spell(key)
            if plan and plan.score > 0:
                choices.append((self.spell_priority(plan), -int(self.data[key]["cmc"]), key))
        return max(choices)[2] if choices and max(choices)[0] > 0 else None
