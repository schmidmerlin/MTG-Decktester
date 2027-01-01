"""Deck-local extension for Relentless Assault; shared rules and opponents unchanged."""
from .alpha_pilot import AlphaPilot
from .spell_policy import Plan

ASSAULT = "Relentless Assault"
ASSAULT_DATA = dict(name=ASSAULT, mana_cost="{2}{R}{R}", cmc=4,
                    type_line="Sorcery", color_identity=["R"], colors=["R"],
                    oracle_text="Untap all creatures that attacked this turn. After this main phase, there is an additional combat phase followed by an additional main phase.",
                    keywords=[], layout="normal")

class AssaultPilot(AlphaPilot):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.data[ASSAULT] = dict(ASSAULT_DATA)
        self.assault_phases = 0

    def plan_spell(self, key, stack_spell=None):
        if key == ASSAULT:
            if self.phase != "main":
                return None
            attackers = [p for p in self.units(0) if getattr(p, "attacked_turn", False)]
            ready = [p for p in attackers if p.power > 0 and p.tapped]
            if not ready:
                return None
            return Plan(key, score=5 + sum(p.power for p in ready) / 2)
        return super().plan_spell(key, stack_spell)

    def resolve_spell(self, key, plan):
        if key != ASSAULT:
            return super().resolve_spell(key, plan)
        for p in self.units():
            if getattr(p, "attacked_turn", False):
                p.tapped = False
        if self.phase == "main":
            self.assault_phases += 1
        self.note("assault_resolved", card=key, additional_phases=self.phase == "main")
        self.sync_mana_count()

    def play_main(self, *, land=True):
        super().play_main(land=land)
        # Resolve the extra combat and main after the current main phase.
        # No second untap occurs at the start of that combat.
        if self.window != "postcombat":
            return
        while self.assault_phases and self.winner is None:
            self.assault_phases -= 1
            self.mana_pool.clear()
            self.sync_mana_count()
            self.phase = "combat"
            self.combat(0)
            while self.extra_combats and self.winner is None:
                self.extra_combats -= 1
                for p in self.units(0):
                    if getattr(p, "attacked_turn", False):
                        p.tapped = False
                self.combat(0)
            self.mana_pool.clear()
            self.sync_mana_count()
            self.phase = "main"
            if self.winner is None:
                super().play_main(land=False)
