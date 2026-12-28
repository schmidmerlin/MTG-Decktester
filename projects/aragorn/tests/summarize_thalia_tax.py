"""Summarise complete paired Thalia diagnostic games without simulating."""
import argparse
from collections import Counter, defaultdict
import gzip
import json
from pathlib import Path
import numpy as np

MODES = ((False, False), (True, False), (False, True), (True, True))


def main():
    p = argparse.ArgumentParser()
    p.add_argument("run", type=Path)
    a = p.parse_args()
    games, events, outcomes = defaultdict(dict), defaultdict(Counter), Counter()
    with gzip.open(a.run / "games.jsonl.gz", "rt") as f:
        for line in f:
            r = json.loads(line)
            mode = r["self_tax"], r["enemy_tax"]
            if r["outcome"] not in ("win", "loss", "draw") or mode in games[r["index"]]:
                raise ValueError("Incomplete or duplicate game")
            games[r["index"]][mode] = int(r["outcome"] == "win")
            outcomes[mode, r["outcome"]] += 1
            events[mode].update(r["stats"])
    if not games or any(set(g) != set(MODES) for g in games.values()):
        raise ValueError("Missing paired seeds")
    x = np.array([[g[m] for m in MODES] for _, g in sorted(games.items())])
    rng = np.random.default_rng(123)
    boot = x[rng.integers(0, len(x), (10000, len(x)))].mean(axis=1)
    weights = dict(self_tax=[-.5,.5,-.5,.5], enemy_tax=[-.5,-.5,.5,.5],
                   interaction=[1,-1,-1,1], both_minus_neither=[-1,0,0,1])
    result = dict(paired_seeds=len(x), modes=[], contrasts={})
    for j,m in enumerate(MODES):
        result["modes"].append(dict(self_tax=m[0],enemy_tax=m[1],wins=int(x[:,j].sum()),
            games=len(x),win_rate=float(x[:,j].mean()),events=dict(events[m]),
            draws=outcomes[m,"draw"]))
    for name, w in weights.items():
        w = np.asarray(w)
        result["contrasts"][name] = dict(difference=float((x @ w).mean()),
            bootstrap_95=[float(z) for z in np.quantile(boot @ w,[.025,.975])],
            nonzero_paired_contrasts=int(np.count_nonzero(x @ w)))
    (a.run / "summary.json").write_text(json.dumps(result,indent=2)+"\n")
    print(json.dumps(result,indent=2))


if __name__ == "__main__":
    main()
