"""Compare two cohorts with identical seed and seat schedules."""
import argparse
import json
import random
from collections import Counter
from pathlib import Path


def load(path):
    return {r["seed"]: r for r in map(json.loads, path.read_text().splitlines())}


def compare(old, new, dest):
    a, b = load(old), load(new)
    if a.keys() != b.keys() or any(a[s]["seat"] != b[s]["seat"] for s in a):
        raise ValueError("Cohorts require identical seeds and seats")
    pairs = Counter((a[s]["outcome"], b[s]["outcome"]) for s in a)
    valid = {"win", "loss", "draw"}
    diffs = [int(b[s]["outcome"] == "win") - int(a[s]["outcome"] == "win")
             for s in a if a[s]["outcome"] in valid and b[s]["outcome"] in valid]
    rng = random.Random(481516)
    bootstrap = sorted(sum(rng.choices(diffs, k=len(diffs)))/len(diffs)*100
                       for _ in range(10000)) if diffs else []
    def summary(rows):
        c = Counter(r["outcome"] for r in rows.values())
        n = sum(c[k] for k in valid)
        return dict(outcomes=dict(c), decided=n, wr=100*c["win"]/n if n else None)
    result = dict(baseline=summary(a), strategic=summary(b),
                  pairs={"/".join(k): v for k,v in sorted(pairs.items())},
                  paired_decided=len(diffs),
                  paired_delta_pp=100*sum(diffs)/len(diffs) if diffs else None,
                  paired_bootstrap_95_pp=[bootstrap[250], bootstrap[9749]] if bootstrap else None,
                  note="Only pairs decided in both arms enter the paired difference. Shared RNG paths can diverge after different actions.")
    dest.write_text(json.dumps(result, indent=2)+"\n")
    return result


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("old", type=Path)
    p.add_argument("new", type=Path)
    p.add_argument("out", type=Path)
    a = p.parse_args()
    compare(a.old, a.new, a.out)
