"""Exploratory ridge logistic regression of game outcomes on deck composition.

Standard library only. Input is JSONL written by run.py. No card rules are inferred.
Coefficients describe relative associations in the sampled swap design.
"""
import argparse
import json
import math
import random
import statistics
from collections import Counter, defaultdict
from pathlib import Path


def sigmoid(z):
    if z >= 0:
        return 1 / (1 + math.exp(-z))
    e = math.exp(z)
    return e / (1 + e)


def load_games(paths):
    rows = []
    seeds = []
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
                    spec = {k: v for k, v in spec.items() if k != "count"}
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
                seeds.append(g["seed"])
                rows.append((Counter(meta["deck_slots"]), int(g["outcome"] == "win"),
                             str(g.get("seat", 0)), tuple(meta["pod"])))
    if not rows:
        raise ValueError("No valid games")
    return rows, excluded, cohort, seeds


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
    contexts = []
    for _, _, seat, pod in rows:
        z = intercept
        if seat in seat_idx:
            z += weights[seat_idx[seat]]
        pod = tuple(sorted(pod))
        if pod in pod_idx:
            z += weights[pod_idx[pod]]
        contexts.append(z)
    p0 = sum(sigmoid(z) for z in contexts) / len(contexts)
    result = []
    for i, name in enumerate(names):
        present = sum(1 for d, _, _, _ in rows if d[name])
        result.append(dict(card=name, reference_count=baseline[name],
                           games_present=present, games_absent=len(rows)-present,
                           log_odds=weights[i],
                           reference_delta_pp=100*(sum(sigmoid(z+weights[i]) for z in contexts)/len(contexts)-p0)))
    return dict(reference_win_probability=p0, penalty=penalty, converged=converged,
                iterations=iteration+1, distinct_designs=len(data),
                cards=sorted(result, key=lambda r: -r["reference_delta_pp"]))


def percentile(values, q):
    values = sorted(values)
    x = (len(values) - 1) * q
    lo = int(x)
    return values[lo] + (values[min(lo + 1, len(values) - 1)] - values[lo]) * (x - lo)


def assess(rows, seeds, baseline, penalty=4.0, repeats=60, seed=1234):
    """Seed-cluster bootstrap measures stability of penalized estimates.

    These are exploratory stability intervals, not calibrated causal CIs.
    """
    if repeats < 20:
        raise ValueError("At least 20 bootstrap repetitions required")
    result = fit(rows, baseline, penalty)
    by_seed = defaultdict(list)
    for s, row in zip(seeds, rows):
        by_seed[s].append(row)
    rng = random.Random(seed)
    clusters = list(by_seed.values())
    estimates = defaultdict(list)
    accepted = 0
    for _ in range(repeats):
        sample = [row for group in rng.choices(clusters, k=len(clusters)) for row in group]
        try:
            model = fit(sample, baseline, penalty)
        except ValueError:
            continue
        if not model["converged"]:
            continue
        accepted += 1
        found = {r["card"]: r["reference_delta_pp"] for r in model["cards"]}
        for card in result["cards"]:
            estimates[card["card"]].append(found.get(card["card"], 0.0))
    # Scale the practical threshold with the observed distribution of effects.
    # A one percentage-point floor avoids declaring tiny differences important.
    magnitudes = [abs(r["reference_delta_pp"]) for r in result["cards"]
                  if r["games_present"] and r["games_absent"]]
    base_wr = result["reference_win_probability"]
    # Percentage-point effects divided by the reference WR in percent.
    relative_floor = 0.025
    threshold = max(100 * base_wr * relative_floor,
                    0.5 * statistics.median(magnitudes)) if magnitudes else 100 * base_wr * relative_floor
    for card in result["cards"]:
        vals = estimates[card["card"]]
        lo = percentile(vals, .025) if vals else None
        hi = percentile(vals, .975) if vals else None
        card["stability_interval_pp"] = [lo, hi]
        card["relative_effect"] = card["reference_delta_pp"] / (100 * base_wr)
        card["relative_stability_interval"] = [lo/(100*base_wr), hi/(100*base_wr)] if lo is not None else None
        card["tag"] = "Uncertain"
        card["tag_reason"] = "Insufficient or unstable evidence"
        if (accepted >= 20 and result["converged"] and card["games_present"] >= 20
                and card["games_absent"] >= 20 and lo is not None):
            if lo > threshold:
                card["tag"], card["tag_reason"] = "Strong", "Positive relative estimate"
            elif hi < -threshold:
                card["tag"], card["tag_reason"] = "Weak", "Negative relative estimate"
            elif lo >= -threshold and hi <= threshold:
                card["tag_reason"] = "Small relative estimate"
    for card in result["cards"]:
        name = card["card"]
        values = {d[name] for d, _, _, _ in rows}
        card["composition_varies"] = len(values) > 1
        if not card["composition_varies"]:
            card["tag"] = "Uncertain"
            card["tag_reason"] = "No variation in deck composition"
    # A cheap sensitivity check for the arbitrary starting penalty.
    sensitivity = {}
    for factor in (0.5, 2.0):
        alt = fit(rows, baseline, penalty * factor)
        sensitivity[str(penalty * factor)] = {
            r["card"]: r["reference_delta_pp"] for r in alt["cards"]
        }
    for card in result["cards"]:
        card["penalty_sensitivity_pp"] = [
            sensitivity[str(penalty * f)][card["card"]] for f in (0.5, 2.0)
        ]
        alt = card["penalty_sensitivity_pp"]
        if card["tag"] == "Strong" and min(alt) <= 0 or card["tag"] == "Weak" and max(alt) >= 0:
            card["tag"] = "Uncertain"
            card["tag_reason"] = "Sensitive to penalty"
    result["next_step_options"] = []
    if any(not c["composition_varies"] for c in result["cards"]):
        result["next_step_options"].append("Repeated Exploratory Swaps")
    if any(c["tag"] == "Uncertain" and c["composition_varies"] for c in result["cards"]):
        result["next_step_options"].append("Review uncertainty or Sample Extension")
    if any(c["tag"] == "Strong" for c in result["cards"]) and any(c["tag"] == "Weak" for c in result["cards"]):
        result["next_step_options"].append("Constrained Swaps Transition")
    result["bootstrap"] = dict(requested=repeats, accepted=accepted,
                               seed_clusters=len(clusters), seed=seed)
    result["threshold_pp"] = threshold
    result["threshold_relative_to_base"] = threshold / (100 * base_wr)
    result["interpretation"] = "Exploratory penalized stability; not causal confidence intervals"
    return result


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("logs", nargs="+", type=Path)
    parser.add_argument("--baseline", required=True, type=Path)
    parser.add_argument("--out", required=True, type=Path)
    parser.add_argument("--penalty", type=float, default=4.0)
    parser.add_argument("--bootstrap", type=int, default=60)
    args = parser.parse_args()
    from pilot import load
    baseline = Counter(load(args.baseline).keys())
    rows, excluded, cohort, seeds = load_games(args.logs)
    result = assess(rows, seeds, baseline, args.penalty, args.bootstrap)
    result.update(cohort=cohort, games=len(rows), excluded=dict(excluded))
    with args.out.open("x", encoding="utf8") as f:
        json.dump(result, f, indent=2)
        f.write("\n")


if __name__ == "__main__":
    main()
