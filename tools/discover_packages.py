"""Exploratory signed packages from schema-2 B4 cast contexts.

Associations are regularised log-odds coefficients, not causal effects.
Split stability is exploratory and is not a significance test.
"""
import argparse
from collections import Counter, defaultdict
import csv
import gzip
import hashlib
import json
import math
from pathlib import Path
import sys

import numpy as np
from sklearn.feature_extraction import DictVectorizer
from sklearn.linear_model import LogisticRegression

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "baseline_v06/engine"))
from package_events import cast_contexts


def fold(game_id):
    return hashlib.sha256(str(game_id).encode()).digest()[0] % 2


def load(run):
    manifest = json.loads((run / "run.json").read_text())
    if manifest["status"] != "finished":
        raise ValueError("Incomplete collection")
    rows, labels, weights, folds = [], [], [], []
    support = Counter()
    games = Counter()
    seen = set()
    for shard in manifest["shards"]:
        with gzip.open(run / shard, "rt", encoding="utf8") as f:
            for line in f:
                r = json.loads(line)
                if r["schema"] != 2 or r["bracket"] != "B4":
                    raise ValueError("Incompatible game record")
                gid = r["game_id"]
                if gid in seen:
                    raise ValueError("Duplicate game")
                seen.add(gid)
                games[r["outcome"]] += 1
                if r["outcome"] not in ("win", "loss", "draw"):
                    continue
                first = {}
                for event, board in cast_contexts(r["events"]):
                    first.setdefault(event["card"], (event, board))
                if not first:
                    continue
                part = fold(gid)
                # Limit each game's influence. Splits are by game, never by cast.
                weight = 1 / math.sqrt(len(first))
                for card, (e, board) in first.items():
                    cre = min(e["creatures"] / 3, 5)
                    power = min(e["power"] / 10, 8)
                    turn = min(e["turn"] / 5, 5)
                    seq = min(e["number"] / 10, 8)
                    features = {"A:" + card: 1, "creatures": cre, "power": power,
                                "turn": turn, "spells": seq, "lands": e["lands"] / 4,
                                "Acre:" + card: cre, "Apow:" + card: power,
                                "Aturn:" + card: turn}
                    for other in board:
                        if other == card:
                            continue
                        features["B:" + other] = 1
                        features["I:" + card + "\x1f" + other] = 1
                        support[card, other, part] += 1
                    # Record absent support for all pairs later from A totals.
                    support[card, None, part] += 1
                    rows.append(features)
                    labels.append(int(r["outcome"] == "win"))
                    weights.append(weight)
                    folds.append(part)
    if not rows or len(set(labels)) < 2:
        raise ValueError("Insufficient valid games")
    return rows, np.array(labels), np.array(weights), np.array(folds), support, games


def fit(x, y, weights):
    if len(set(y)) < 2:
        raise ValueError("Both outcomes required in each split")
    model = LogisticRegression(C=1, solver="liblinear", max_iter=300, random_state=19)
    model.fit(x, y, sample_weight=weights)
    return model.coef_[0]


def make_groups(edges):
    # Overlapping, seed-based groups. Missing edges are unknown, not negative.
    adjacency = defaultdict(dict)
    for a, b, w in edges:
        adjacency[a][b] = w
        adjacency[b][a] = w
    candidates = {}
    seeds = sorted(((w, a, b) for a, b, w in edges if w > 0), reverse=True)
    for _, a, b in seeds:
        group = {a, b}
        while len(group) < 5:
            choices = set.intersection(*(set(adjacency[n]) for n in group)) - group
            choices = [n for n in choices if all(adjacency[n][q] > 0 for q in group)]
            if not choices:
                break
            group.add(max(choices, key=lambda n: (sum(adjacency[n][q] for q in group), n)))
        if len(group) < 3:
            continue
        key = tuple(sorted(group))
        vals = [adjacency[a][b] for i, a in enumerate(key) for b in key[i+1:]]
        candidates[key] = sum(vals) / len(vals)
    return sorted(((score, group) for group, score in candidates.items()), reverse=True), adjacency


def write_csv(path, rows, fields):
    with path.open("w", encoding="utf8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=fields)
        w.writeheader()
        w.writerows(rows)


def main():
    p = argparse.ArgumentParser()
    p.add_argument("run", type=Path)
    a = p.parse_args()
    rows, y, weights, folds, support, games = load(a.run)
    vec = DictVectorizer(dtype=np.float64)
    x = vec.fit_transform(rows)
    del rows
    names = vec.get_feature_names_out()
    full = fit(x, y, weights)
    halves = [fit(x[folds == f], y[folds == f], weights[folds == f]) for f in (0, 1)]
    directed = []
    general = []
    undirected = defaultdict(list)
    for k, name in enumerate(names):
        if name.startswith("Acre:"):
            general.append(dict(card=name[5:], creature_log_odds_per_3=float(full[k]),
                                split0=float(halves[0][k]), split1=float(halves[1][k])))
        if not name.startswith("I:"):
            continue
        card, permanent = name[2:].split("\x1f")
        n0, n1 = (support[card, permanent, f] for f in (0, 1))
        absent0, absent1 = (support[card, None, f] - support[card, permanent, f] for f in (0, 1))
        if min(n0, n1, absent0, absent1) < 5 or n0+n1 < 20 or absent0+absent1 < 20:
            continue
        c, h0, h1 = float(full[k]), float(halves[0][k]), float(halves[1][k])
        stable = c*h0 > 0 and c*h1 > 0
        row = dict(card=card, permanent=permanent, present_n=n0+n1, absent_n=absent0+absent1,
                   log_odds=c, split0=h0, split1=h1, sign_stable=stable)
        directed.append(row)
        if stable:
            # Conservative sign-consistent weight; not a confidence bound.
            weight = math.copysign(min(abs(c), abs(h0), abs(h1)), c)
            undirected[tuple(sorted((card, permanent)))].append(weight)
    edges = [(a, b, sum(ws)/len(ws)) for (a, b), ws in undirected.items()
             if abs(sum(ws)/len(ws)) >= .08]
    groups, adj = make_groups(edges)
    out = a.run / "analysis"
    out.mkdir(exist_ok=False)
    directed.sort(key=lambda r: abs(r["log_odds"]), reverse=True)
    write_csv(out / "interactions.csv", directed,
              ["card", "permanent", "present_n", "absent_n", "log_odds", "split0", "split1", "sign_stable"])
    write_csv(out / "general.csv", general,
              ["card", "creature_log_odds_per_3", "split0", "split1"])
    write_csv(out / "network.csv", [dict(card_a=a, card_b=b, weight=w) for a,b,w in sorted(edges)],
              ["card_a", "card_b", "weight"])
    write_csv(out / "groups.csv", [dict(score=s, cards=" | ".join(g)) for s,g in groups],
              ["score", "cards"])
    negative = sorted(((w,a,b) for a,b,w in edges if w < 0))
    summary = dict(games=dict(games), cast_rows=len(y), features=x.shape[1],
                   supported_directed=len(directed), stable_edges=len(edges),
                   negative_edges=len(negative), groups=len(groups),
                   top_groups=[dict(score=s,cards=g) for s,g in groups[:12]],
                   negative=[dict(weight=w, cards=[a,b]) for w,a,b in negative[:12]],
                   positive=[dict(weight=w,cards=[a,b]) for a,b,w in sorted(edges,key=lambda x:-x[2])[:12]],
                   caveat="Exploratory regularised associations. Split signs are stability checks, not causal effects or significance.")
    (out / "summary.json").write_text(json.dumps(summary, indent=2) + "\n")
    print(json.dumps(summary, indent=2))


if __name__ == "__main__":
    main()
