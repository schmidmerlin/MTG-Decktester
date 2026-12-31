"""Replay a small stratified sample of the restored baseline with decision traces."""
import json
import csv
from collections import Counter
from .audit import HERE
from .pilot_review import TraceMixin
from .strategy import StrategicPilot
from .run_b3 import game

class TracedStrategic(TraceMixin, StrategicPilot):
    pass

def main():
    source = HERE / "results/optimization_review/aggro_confirm.csv"
    with source.open(newline="") as f:
        rows = list(csv.DictReader(f))
    selected = [r for r in rows if r["original"] == "loss"][:8] + [r for r in rows if r["original"] == "win"][:4]
    dest = HERE / "results/pool_diagnostics"
    dest.mkdir(exist_ok=True)
    counts = Counter()
    with (dest / "games.jsonl").open("w") as f:
        for r in sorted(selected, key=lambda x: int(x["seed"])):
            g = game(int(r["seed"]), int(r["seat"]), TracedStrategic)
            if g["outcome"] != r["original"]:
                raise RuntimeError("Trace changed simulation")
            counts[g["outcome"]] += 1
            f.write(json.dumps(g, separators=(",", ":")) + "\n")
    print(dict(counts))

if __name__ == "__main__":
    main()
