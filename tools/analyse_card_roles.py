"""Analyse existing cast-boundary logs using overlapping functional roles.

No simulations are run. The first cast of each card per game is the unit of
observation. The 2k/3k split is by game, never by cast.
"""
import argparse
from collections import Counter, defaultdict
import csv
import gzip
import json
from pathlib import Path
import sys

from card_roles import ROOT, build_registry
sys.path.insert(0, str(ROOT / "baseline_v06" / "engine"))
from package_events import cast_contexts

BOARD_ROLES = ("ramp", "mana_creature", "advantage", "draw", "tutor",
               "interaction", "counter", "stax", "combat", "finisher",
               "tokens", "engine", "early_mana_creature", "variable_mana_creature",
               "flex_mana_creature", "conditional_mana_creature")
FOCAL_ROLES = BOARD_ROLES + ("creature", "early_creature", "late_creature",
                            "commander", "intruder")


def roles(name, registry):
    card = registry[name]
    result = set(card["tags"]) | {"all"}
    if "Creature" in card["types"]:
        result.add("creature")
        if card["curve"] in ("early", "late"):
            result.add(card["curve"] + "_creature")
    mana = card["mana_output"]
    if mana:
        amount, colours, _, conditional = mana
        if card["curve"] == "early":
            result.add("early_mana_creature")
        if amount == "variable":
            result.add("variable_mana_creature")
        if colours in ("multiple_colours", "any_colour", "conditional_any"):
            result.add("flex_mana_creature")
        if conditional:
            result.add("conditional_mana_creature")
    if name == "Aragorn, the Uniter":
        result.add("commander")
    if name == "Intruder Alarm":
        result.add("intruder")
    return result


def collect(run, registry):
    rows, counts, seen = [], Counter(), set()
    for shard in run["shards"]:
        with gzip.open(run["directory"] / shard, "rt", encoding="utf8") as stream:
            for line in stream:
                game = json.loads(line)
                ident = game["game_id"]
                if ident in seen:
                    raise ValueError("Duplicate game")
                seen.add(ident)
                counts[game["outcome"]] += 1
                if game["outcome"] not in ("win", "loss", "draw"):
                    continue
                first = set()
                for event, board in cast_contexts(game["events"]):
                    name = event["card"]
                    if name not in registry or any(n not in registry for n in board):
                        raise ValueError("Unknown card in log: " + name + " / " +
                                         str(set(board) - registry.keys()))
                    if name in first:
                        continue
                    first.add(name)
                    # Each role counts a permanent once, even when it has other roles.
                    board_counts = Counter(t for n in board for t in roles(n, registry))
                    rows.append((ident, name, event["turn"], event["number"],
                                 event["creatures"], event["power"], event["lands"],
                                 int(game["outcome"] == "win"), board_counts,
                                 "Aragorn, the Uniter" in board, "Intruder Alarm" in board))
    return rows, counts


def write_csv(path, fields, rows):
    with path.open("w", newline="", encoding="utf8") as f:
        w = csv.DictWriter(f, fieldnames=fields)
        w.writeheader()
        w.writerows(rows)


def summarize(rows, registry):
    cells = defaultdict(lambda: [0, 0, set(), 0])
    for game, name, turn, _, _, _, _, win, board, _, _ in rows:
        for focal in roles(name, registry).intersection(FOCAL_ROLES):
            for role in BOARD_ROLES:
                bucket = str(min(board[role], 2)) if board[role] < 2 else "2+"
                a = cells[focal, role, bucket]
                a[0] += 1
                a[1] += win
                a[2].add(game)
                a[3] += turn
    return [dict(focal=f, board=b, count=c, casts=n, games=len(g), wins=w,
                 win_rate=round(w/n, 6), mean_turn=round(t/n, 3))
            for (f,b,c),(n,w,g,t) in sorted(cells.items())]


def model_check(rows, registry, split):
    import numpy as np
    from sklearn.linear_model import LogisticRegression
    from sklearn.feature_extraction import DictVectorizer
    from sklearn.metrics import log_loss, brier_score_loss
    from threadpoolctl import threadpool_limits

    base, enriched, outcomes, ids = [], [], [], []
    for game, name, turn, number, creatures, power, lands, win, board, commander, alarm in rows:
        # Fixed bins allow nonlinear relationships without using future information.
        d = {"card=" + name: 1, "turn": min(turn, 20) / 5,
             "turn_bin=" + str(min(turn, 12)): 1,
             "spell_number": min(number, 35) / 10,
             "creatures": min(creatures, 12) / 3, "power": min(max(power, 0), 40) / 10,
             "lands": min(lands, 12) / 3}
        e = dict(d)
        focal = roles(name, registry).intersection(FOCAL_ROLES)
        for role in BOARD_ROLES:
            count = min(board[role], 3)
            e["board=" + role] = count / 2
            for f in focal:
                e["cross=" + f + "|" + role] = count / 2
        e["commander_present"] = int(commander)
        e["alarm_present"] = int(alarm)
        for f in focal:
            e["cross=" + f + "|commander_present"] = int(commander)
            e["cross=" + f + "|alarm_present"] = int(alarm)
        base.append(d)
        enriched.append(e)
        outcomes.append(win)
        ids.append(game)
    y = np.asarray(outcomes)
    train = np.asarray(ids) < split
    if not train.any() or train.all():
        raise ValueError("Both game partitions required")
    result = {}
    predictions = []
    with threadpool_limits(limits=1):
        for label, data in (("baseline", base), ("roles", enriched)):
            vec = DictVectorizer()
            x = vec.fit_transform([d for d, keep in zip(data, train) if keep])
            test = vec.transform([d for d, keep in zip(data, train) if not keep])
            model = LogisticRegression(C=0.1, max_iter=500, solver="liblinear", random_state=0)
            model.fit(x, y[train])
            p = model.predict_proba(test)[:, 1]
            predictions.append(p)
            result[label] = dict(features=x.shape[1], log_loss=log_loss(y[~train], p),
                                 brier=brier_score_loss(y[~train], p))
    # Resample games, preserving all casts within each game.
    test_ids = np.asarray(ids)[~train]
    truth = y[~train]
    p, q = [np.clip(a, 1e-12, 1-1e-12) for a in predictions]
    delta = -(truth*np.log(p)+(1-truth)*np.log(1-p)) + (truth*np.log(q)+(1-truth)*np.log(1-q))
    _, inverse = np.unique(test_ids, return_inverse=True)
    sums = np.bincount(inverse, weights=delta)
    ns = np.bincount(inverse)
    rng = np.random.default_rng(20261228)
    boot = []
    for _ in range(1000):
        idx = rng.integers(0, len(ns), len(ns))
        boot.append(sums[idx].sum()/ns[idx].sum())
    result["improvement_baseline_minus_roles"] = dict(log_loss=float(delta.mean()),
        cluster_bootstrap_95=[float(x) for x in np.quantile(boot, [.025,.975])])
    result["split"] = dict(train_casts=int(train.sum()), test_casts=int((~train).sum()),
                           train_games=len(set(np.asarray(ids)[train])),
                           test_games=len(ns), split_game_id=split)
    residuals = residual_contexts([r for r, keep in zip(rows, train) if not keep],
                                  registry, predictions[0])
    triples = joint_contexts([r for r, keep in zip(rows, train) if not keep], registry, predictions[0])
    return result, residuals, triples


def residual_contexts(rows, registry, predicted):
    """Exploratory presence contrasts against the held-out baseline prediction.

    Standard errors cluster by game. These are uncorrected for multiple
    comparisons and do not identify causal effects.
    """
    import numpy as np
    _, game_index = np.unique([r[0] for r in rows], return_inverse=True)
    n_games = int(game_index.max()) + 1
    y = np.asarray([r[7] for r in rows])
    residual = y - predicted
    focal_sets = [roles(r[1], registry) for r in rows]
    output = []
    for focal in ("all",) + FOCAL_ROLES:
        selected = np.asarray([focal in s for s in focal_sets])
        for board_role in BOARD_ROLES:
            present = np.asarray([r[8][board_role] > 0 for r in rows])
            a, b = selected & present, selected & ~present
            na, nb = int(a.sum()), int(b.sum())
            ga, gb = len(set(game_index[a])), len(set(game_index[b]))
            if min(ga, gb) < 50:
                continue
            ma, mb = float(residual[a].mean()), float(residual[b].mean())
            influence = np.zeros(n_games)
            np.add.at(influence, game_index[a], (residual[a] - ma) / na)
            np.add.at(influence, game_index[b], -(residual[b] - mb) / nb)
            se = float(np.sqrt((influence**2).sum() * n_games / (n_games-1)))
            delta = ma - mb
            output.append(dict(focal=focal, board=board_role, present_casts=na,
                absent_casts=nb, present_games=ga, absent_games=gb,
                present_wr=round(float(y[a].mean()), 6), absent_wr=round(float(y[b].mean()), 6),
                residual_difference=round(delta, 6), cluster_se=round(se, 6),
                lower_95=round(delta-1.96*se, 6), upper_95=round(delta+1.96*se, 6)))
    return output



def joint_contexts(rows, registry, predicted):
    """Explore two simultaneous board roles within a focal role, on held-out games."""
    import itertools
    import numpy as np
    _, gi = np.unique([r[0] for r in rows], return_inverse=True)
    ng = int(gi.max()) + 1
    y = np.asarray([r[7] for r in rows])
    residual = y - predicted
    fs = [roles(r[1], registry) for r in rows]
    board = {b: np.asarray([r[8][b] > 0 for r in rows])
             for b in ("mana_creature", "variable_mana_creature", "draw", "stax", "combat", "tokens")}
    board["commander_present"] = np.asarray([r[9] for r in rows])
    board["alarm_present"] = np.asarray([r[10] for r in rows])
    out = []
    for focal in ("finisher", "draw", "tutor", "creature", "commander", "intruder"):
        selected = np.asarray([focal in f for f in fs])
        for a, b in itertools.combinations(board, 2):
            masks = [selected & (board[a] == x) & (board[b] == z)
                     for x,z in ((False,False),(False,True),(True,False),(True,True))]
            ns = [int(m.sum()) for m in masks]
            gs = [len(set(gi[m])) for m in masks]
            if min(gs) < 50:
                continue
            means = [float(residual[m].mean()) for m in masks]
            delta = means[3] - means[2] - means[1] + means[0]
            influence = np.zeros(ng)
            for m, n, mean, sign in zip(masks, ns, means, (1,-1,-1,1)):
                np.add.at(influence, gi[m], sign * (residual[m]-mean)/n)
            se = float(np.sqrt((influence**2).sum()*ng/(ng-1)))
            row = dict(focal=focal, board_a=a, board_b=b)
            for label, m, n, g in zip(("00","01","10","11"), masks, ns, gs):
                row.update({f"casts_{label}": n, f"games_{label}": g,
                            f"wr_{label}": round(float(y[m].mean()), 6)})
            row.update(residual_interaction=round(delta, 6), lower_95=round(delta-1.96*se, 6),
                       upper_95=round(delta+1.96*se, 6))
            out.append(row)
    return out

def main():
    p = argparse.ArgumentParser()
    p.add_argument("run", type=Path)
    p.add_argument("output", type=Path)
    args = p.parse_args()
    run = json.loads((args.run / "run.json").read_text())
    run["directory"] = args.run
    registry = build_registry()
    rows, counts = collect(run, registry)
    args.output.mkdir(parents=True, exist_ok=False)
    write_csv(args.output/"role_contexts.csv", ["focal","board","count","casts","games","wins","win_rate","mean_turn"],
              summarize(rows, registry))
    (args.output/"registry.json").write_text(json.dumps(registry, indent=2, ensure_ascii=False)+"\n")
    model, residuals, triples = model_check(rows, registry, run["start"]+2000)
    write_csv(args.output/"heldout_residuals.csv", list(residuals[0]), residuals)
    if triples:
        write_csv(args.output/"heldout_joint_roles.csv", list(triples[0]), triples)
    metrics = dict(outcomes=dict(counts), first_casts=len(rows), games_with_casts=len({r[0] for r in rows}),
                   model=model)
    (args.output/"metrics.json").write_text(json.dumps(metrics, indent=2)+"\n")
    # Special cards retain their identity for contextual review.
    keys = []
    for key in ("Aragorn, the Uniter", "Intruder Alarm"):
        for role in BOARD_ROLES + ("commander_present", "alarm_present"):
            cells = defaultdict(list)
            for row in rows:
                if row[1] != key:
                    continue
                count = row[8][role] if role in BOARD_ROLES else row[9 if role=="commander_present" else 10]
                cells[min(int(count), 2)].append(row)
            for count, group in sorted(cells.items()):
                wins = sum(r[7] for r in group)
                keys.append(dict(card=key, board=role, count="2+" if count==2 else str(count),
                                 casts=len(group), wins=wins, win_rate=round(wins/len(group),6),
                                 mean_turn=round(sum(r[2] for r in group)/len(group),3)))
    write_csv(args.output/"key_cards.csv", ["card","board","count","casts","wins","win_rate","mean_turn"], keys)
    print(json.dumps(metrics, indent=2))


if __name__ == "__main__":
    main()
