"""Paired, small diagnostic runs. Selection is fixed before running."""
import argparse
import json
from collections import Counter
from pathlib import Path
from .pilot_review import TraceMixin, TracedBaseline, selected, historical
from .strategy import StrategicPilot
from .run_b3 import game


class TracedStrategic(TraceMixin, StrategicPilot):
    pass


def run(dest):
    dest.mkdir(parents=True, exist_ok=False)
    seeds = selected() + list(range(921000, 921012))
    hist = {r["seed"]: r for r in historical()}
    summary = []
    examples = {920000, 920005, 920007, 920008}
    with (dest / "pairs.jsonl").open("w") as pairs, (dest / "examples.jsonl").open("w") as examples_file:
        for seed in seeds:
            seat = (seed - 920000) % 4
            a = game(seed, seat, TracedBaseline)
            b = game(seed, seat, TracedStrategic)
            if seed in hist and (a["outcome"], a["round"]) != (hist[seed]["outcome"], hist[seed]["round"]):
                raise RuntimeError(f"Historical replay mismatch {seed}")
            def metrics(g):
                d = [x for x in g["decisions"] if x["kind"] == "gandalf"]
                return dict(outcome=g["outcome"], round=g["round"], triggers=len(d),
                            free_choices=sum(x["chosen"] is not None for x in d))
            row = dict(seed=seed, seat=seat, baseline=metrics(a), strategic=metrics(b))
            summary.append(row)
            pairs.write(json.dumps(row)+"\n")
            if seed in examples:
                for name, g in (("baseline", a), ("strategic", b)):
                    examples_file.write(json.dumps(dict(pilot=name, **g), separators=(",", ":"))+"\n")
    counts = Counter((r["baseline"]["outcome"], r["strategic"]["outcome"]) for r in summary)
    (dest / "summary.json").write_text(json.dumps(dict(
        games_per_pilot=len(seeds), pairs={"/".join(k): v for k,v in counts.items()},
        selection="12 historical outcome-stratified replays and 12 fresh consecutive seeds"), indent=2)+"\n")


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("--out", type=Path, required=True)
    run(p.parse_args().out)
