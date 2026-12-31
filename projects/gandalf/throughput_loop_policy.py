"""Avoid repeated mandatory Naru/creature-copy chains by choosing new targets."""
from dataclasses import replace
from .throughput_pilot import ThroughputPilot, COPY_SPELLS


class LoopSafePilot(ThroughputPilot):
    def copy_fixture_spell(self, key, plan, count=1):
        if key in COPY_SPELLS and plan.targets:
            target = plan.targets[0]
            original = next((s for s in self.pending_gandalf
                if getattr(s, "spell_key", None) == key
                and getattr(s, "spell_plan", None) is plan), None)
            if original is not None and self.permanent_name(target) == "Naru Meha, Master Wizard":
                seen = getattr(self, "_naru_copy_seen", {})
                marker = id(original)
                seen[marker] = seen.get(marker, 0) + 1
                self._naru_copy_seen = seen
                if seen[marker] > 1:
                    alternatives = [p for p in self.copy_options() if p is not target
                        and self.permanent_name(p) != "Naru Meha, Master Wizard"
                        and self.legal(p, "copy", 0)]
                    if alternatives:
                        target = max(alternatives, key=self.copy_value)
                        plan = replace(plan, targets=(target,))
                        self.note("copy_retarget", card=key, target=target.uid)
                    else:
                        # With no alternative legal target the mandatory loop
                        # cannot be broken by this pilot.
                        self.winner = -1
                        self.reason = "mandatory copy loop"
                        self.pending_gandalf.clear()
                        return
        return super().copy_fixture_spell(key, plan, count)
