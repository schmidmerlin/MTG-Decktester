"""Paired B3 experiment for Monastery Mentor. Never changes the active deck."""
import argparse
import json
from pathlib import Path
from unittest.mock import patch

from .run_pool import PoolPilot, readiness
from .pool_review import zones
from .rules import spell_type
from . import run_b3
from .paired_review import compare

MENTOR = "Monastery Mentor"
OUT = "Wizard's Staff"
MENTOR_DATA = dict(name=MENTOR, mana_cost="{2}{W}", cmc=3,
    type_line="Creature — Human Monk", color_identity=["W"], colors=["W"],
    power="2", toughness="2", keywords=["Prowess"], layout="normal",
    oracle_text="Prowess\nWhenever you cast a noncreature spell, create a 1/1 white Monk creature token with prowess.")


class MentorPilot(PoolPilot):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.data[MENTOR] = MENTOR_DATA

    def permanent_score(self, key):
        if key == MENTOR:
            return 15 if self.development_stage() != "finish" else 12
        return super().permanent_score(key)

    def queue_all_cast_triggers(self, key, plan=None):
        noncreature = "Creature" not in set(spell_type(self.data[key]).split())
        # Snapshot before resolving the token trigger.
        sources = list(self.pieces(0)) if noncreature else []
        super().queue_all_cast_triggers(key, plan)
        for p in sources:
            name = self.permanent_name(p)
            if p.token and getattr(p, "mentor_monk", False):
                self.queue_ability(p, "Prowess", lambda p=p: self.boost(p, 1, 1), cast_event=True)
            if name == MENTOR:
                def monk():
                    q = self.make_token("Monk", 1, 1, ("prowess",))
                    q.mentor_monk = True
                self.queue_ability(p, "Monastery Mentor", monk, cast_event=True)


def run(out, n, seed):
    if not 1 <= n <= 300 or not readiness()["ready"]:
        raise ValueError("Preflight required; 1–300 games per arm")
    out.mkdir(parents=True, exist_ok=False)
    z = zones()
    assert OUT in z["Maindeck"] and MENTOR not in z["Maindeck"]
    variant = dict(z, Maindeck=[MENTOR if k == OUT else k for k in z["Maindeck"]])
    for label, deck, pilot in (("baseline", z, MentorPilot), ("mentor", variant, MentorPilot)):
        with (out / (label + ".jsonl")).open("w") as f, patch.object(run_b3, "deck", return_value=deck):
            for i in range(n):
                g = run_b3.game(seed+i, i % 4, pilot)
                g.pop("events", None)
                f.write(json.dumps(g, separators=(",", ":")) + "\n")
    return compare(out / "baseline.jsonl", out / "mentor.jsonl", out / "comparison.json")


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("--execute", action="store_true")
    p.add_argument("--out", type=Path, required=True)
    p.add_argument("--games", type=int, default=300)
    p.add_argument("--seed", type=int, default=981000)
    a = p.parse_args()
    if not a.execute:
        p.error("Pass --execute to run the paired experiment")
    print(json.dumps(run(a.out, a.games, a.seed), indent=2))
