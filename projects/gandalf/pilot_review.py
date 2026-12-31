"""Read-only decision instrumentation and paired pilot diagnostics."""
import argparse
import json
from pathlib import Path
from collections import Counter
from .playable import GandalfPilot, ADVENTURES
from .rules import GANDALF, spell_type
from .run_b3 import game
from .audit import HERE


class TraceMixin:
    def __init__(self, *args, **kwargs):
        self.decisions = []
        super().__init__(*args, **kwargs)

    def snapshot(self):
        return dict(turn=self.players[0].turns, round=self.round,
                    window=getattr(self, "window", "setup"),
                    hand=list(self.hand), mana_available=len(self.mana_pool) + len(self.land_sources()),
                    legends=self.wizard_count(legendary=True),
                    wizards=self.wizard_count(),
                    board=[self.permanent_name(p) for p in self.pieces(0)])

    def record_gandalf_choice(self, legal, chosen, limit):
        options = []
        for k in legal:
            plan = self.plan_spell(k)
            options.append(dict(card=k, score=plan.score if plan else None,
                                priority=self.spell_priority(plan) if plan and hasattr(self, "spell_priority") else None,
                                modes=list(plan.modes) if plan else [],
                                targets=[getattr(p, "uid", str(p)) for p in plan.targets] if plan else []))
        self.decisions.append(dict(kind="gandalf", chosen=chosen, limit=limit,
                                   options=options, **self.snapshot()))

    def record_main_choice(self, choices, chosen):
        self.decisions.append(dict(kind="main", chosen=chosen,
                                   reserved=self.reserve_for_combat() if hasattr(self, "reserve_for_combat") else None,
                                   options=[dict(card=k, score=s) for s,k in sorted(choices, reverse=True)],
                                   **self.snapshot()))

    def answer(self, i, kind, why):
        snap = self.snapshot() if i == 0 and kind == "counter" else None
        result = super().answer(i, kind, why)
        if snap is not None:
            self.decisions.append(dict(kind="counter_window", reason=why, used=result, **snap))
        return result

    def respond_remove(self, i, p, why):
        snap = self.snapshot() if i == 0 else None
        result = super().respond_remove(i, p, why)
        if snap is not None:
            self.decisions.append(dict(kind="removal_window", reason=why,
                                       target=p.uid, used=result, **snap))
        return result


class TracedBaseline(TraceMixin, GandalfPilot):
    pass


def historical():
    return [json.loads(line) for line in (HERE / "results/b3_n300/cohort.jsonl").read_text().splitlines()]


def selected():
    rows = historical()
    # Fixed strata from the historical cohort. No future information reaches the pilot.
    losses = [r for r in rows if r["outcome"] == "loss"]
    wins = [r for r in rows if r["outcome"] == "win"]
    return sorted({r["seed"] for r in losses[:8] + wins[:4]})


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--out", type=Path, required=True)
    p.add_argument("--seeds", nargs="*", type=int)
    a = p.parse_args()
    hist = {r["seed"]: r for r in historical()}
    with a.out.open("x") as f:
        for seed in a.seeds or selected():
            seat = (seed-920000) % 4
            result = game(seed, seat, TracedBaseline)
            old = hist[seed]
            if result["outcome"] != old["outcome"] or result["round"] != old["round"]:
                raise RuntimeError(f"Historical replay differs for {seed}")
            f.write(json.dumps(result, separators=(",", ":"))+"\n")


if __name__ == "__main__":
    main()
