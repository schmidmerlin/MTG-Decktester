"""Exploratory ridge logistic regression of game outcomes on deck composition.

Standard library only. Input is JSONL written by run.py. No card rules are inferred.
Coefficients describe relative associations in the sampled swap design.
"""
import argparse
import csv
import json
import math
from collections import Counter, defaultdict
from pathlib import Path


def sigmoid(z):
    if z >= 0:
        return 1 / (1 + math.exp(-z))
    e = math.exp(z)
    return e / (1 + e)


def load_games(paths):
    rows = []
    cohort = None
    seen = set()
    excluded = Counter()
    specs = {}
    for path in paths:
        with open(path, encoding="utf8") as f:
            for line in f:
                if not line.strip():
                    continue
                g = json.loads(line)
                if g.get("outcome") not in ("win", "loss", "draw"):
                    excluded[g.get("outcome", "missing")] += 1
                    continue
                meta = g.get("swap_log")
                if not meta or meta.get("schema") != 1:
                    raise ValueError("Missing swap_log schema 1; regenerate logs with run.py")
                for name, spec in meta["card_specs"].items():
                    if name in specs and specs[name] != spec:
                        raise ValueError("Inconsistent card definition: " + name)
                    specs[name] = spec
                key = (meta["cohort"], tuple(sorted(meta["deck_slots"])), g["seed"])
                if key in seen:
                    raise ValueError("Duplicate seed within cohort: " + str(key))
                seen.add(key)
                if cohort is None:
                    cohort = meta["cohort"]
                if cohort != meta["cohort"]:
                    raise ValueError("Mixed test conditions; analyse cohorts separately")
                if len(meta["deck_slots"]) != 100:
                    raise ValueError("Expected 100 deck slots")
                rows.append((Counter(meta["deck_slots"]), int(g["outcome"] == "win"),
                             str(g.get("seat", 0)), tuple(meta["pod"])))
    if not rows:
        raise ValueError("No valid games")
    return rows, excluded, cohort


def fit(rows, baseline, penalty=4.0, iterations=150):
    if penalty <= 0:
        raise ValueError("Ridge penalty must be positive")
    names = sorted(set(baseline).union(*(set(d) for d, _, _, _ in rows)))
    # Center composition on the reference list. Seat and opponent mix are
    # nuisance covariates, never future game information.
    features = ["card:" + n for n in names]
    seats = sorted({s for _, _, s, _ in rows})
    pods = sorted({tuple(sorted(p)) for _, _, _, p in rows})
    features += ["seat:" + s for s in seats[1:]]
    features += ["pod:" + repr(p) for p in pods[1:]]
    index = {n: i for i, n in enumerate(names)}
    seat_idx = {s: len(names) + i for i, s in enumerate(seats[1:])}
    pod_idx = {p: len(names) + len(seat_idx) + i for i, p in enumerate(pods[1:])}
    # Aggregate identical design rows for efficient fitting.
    groups = defaultdict(lambda: [0, 0])
    for deck, win, seat, pod in rows:
        x = {index[n]: deck[n] - baseline[n] for n in names if deck[n] != baseline[n]}
        if seat in seat_idx:
            x[seat_idx[seat]] = 1
        p = tuple(sorted(pod))
        if p in pod_idx:
            x[pod_idx[p]] = 1
        key = tuple(sorted(x.items()))
        groups[key][0] += 1
        groups[key][1] += win
    data = [(x, n, w) for x, (n, w) in groups.items()]
    weights = [0.0] * len(features)
    wins = sum(w for _, _, w in data)
    total = sum(n for _, n, _ in data)
    if wins in (0, total):
        raise ValueError("Both wins and non-wins required")
    intercept = math.log(wins / (total - wins))
    eta = [intercept] * len(data)
    columns = [[] for _ in weights]
    for j, (x, _, _) in enumerate(data):
        for i, v in x:
            columns[i].append((j, v))
    converged = False
    for iteration in range(iterations):
        largest = 0.0
        probs = [sigmoid(z) for z in eta]
        grad = sum(w - n*p for (_, n, w), p in zip(data, probs))
        hess = sum(n*p*(1-p) for (_, n, _), p in zip(data, probs))
        delta = max(-1, min(1, grad / max(hess, 1e-9)))
        intercept += delta
        eta = [z + delta for z in eta]
        largest = abs(delta)
        for i, col in enumerate(columns):
            grad = -penalty * weights[i]
            hess = penalty
            for j, v in col:
                _, n, w = data[j]
                p = sigmoid(eta[j])
                grad += v * (w - n*p)
                hess += v*v*n*p*(1-p)
            delta = max(-1, min(1, grad / hess))
            weights[i] += delta
            largest = max(largest, abs(delta))
            for j, v in col:
                eta[j] += delta * v
        if largest < 1e-6:
            converged = True
            break
    # Convert relative log odds to percentage points at the reference
    # intercept. This is a model contrast, not a legal one-card deck swap.
    p0 = sigmoid(intercept)
    result = []
    for i, name in enumerate(names):
        present = sum(1 for d, _, _, _ in rows if d[name])
        result.append(dict(card=name, reference_count=baseline[name],
                           games_present=present, games_absent=len(rows)-present,
                           log_odds=weights[i],
                           reference_delta_pp=100*(sigmoid(intercept+weights[i])-p0)))
    return dict(reference_win_probability=p0, penalty=penalty, converged=converged,
                iterations=iteration+1, distinct_designs=len(data),
                cards=sorted(result, key=lambda r: -r["reference_delta_pp"]))


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("logs", nargs="+", type=Path)
    parser.add_argument("--baseline", required=True, type=Path)
    parser.add_argument("--out", required=True, type=Path)
    parser.add_argument("--penalty", type=float, default=4.0)
    args = parser.parse_args()
    from pilot import load
    baseline = Counter(load(args.baseline).keys())
    rows, excluded, cohort = load_games(args.logs)
    result = fit(rows, baseline, args.penalty)
    result.update(cohort=cohort, games=len(rows), excluded=dict(excluded))
    with args.out.open("x", encoding="utf8") as f:
        json.dump(result, f, indent=2)
        f.write("\n")


if __name__ == "__main__":
    main()
