"""Audit printed spell colours and commander contexts in existing package logs."""
import argparse
from collections import Counter
import csv
import gzip
import hashlib
import json
from pathlib import Path
import sys
import numpy as np
from sklearn.feature_extraction import DictVectorizer
from sklearn.linear_model import LogisticRegression
from threadpoolctl import threadpool_limits

from card_roles import ROOT, build_registry
sys.path.insert(0, str(ROOT / "baseline_v06" / "engine"))
from package_events import cast_contexts

CMD = "Aragorn, the Uniter"
COLOURS = "WUBRG"


def read_rows(run_dir, registry):
    manifest = json.loads((run_dir / "run.json").read_text())
    rows = []
    seen_games = set()
    for shard in manifest["shards"]:
        with gzip.open(run_dir / shard, "rt", encoding="utf8") as f:
            for line in f:
                game = json.loads(line)
                gid = game["game_id"]
                if gid in seen_games:
                    raise ValueError("Duplicate game")
                seen_games.add(gid)
                if game["outcome"] not in ("win", "loss", "draw"):
                    continue
                first = set()
                for e, board in cast_contexts(game["events"]):
                    name = e["card"]
                    if name in first:
                        continue
                    first.add(name)
                    creatures = [n for n in board if "Creature" in registry[n]["types"]]
                    board_colours = Counter(c for n in creatures for c in registry[n]["colors"])
                    rows.append(dict(game=gid, card=name, turn=e["turn"], number=e["number"],
                        creatures=e["creatures"], power=e["power"], lands=e["lands"],
                        win=int(game["outcome"] == "win"), commander=CMD in board,
                        board_colours=board_colours, board_creature_names=len(creatures)))
    return rows


def oof(rows):
    features = []
    for r in rows:
        features.append({"card="+r["card"]: 1, "turn": min(r["turn"],20)/5,
            "turn_bin="+str(min(r["turn"],12)): 1, "number": min(r["number"],35)/10,
            "creatures": min(r["creatures"],12)/3, "power": min(max(r["power"],0),40)/10,
            "lands": min(r["lands"],12)/3})
    y = np.asarray([r["win"] for r in rows])
    fold = np.asarray([int.from_bytes(hashlib.sha256(str(r["game"]).encode()).digest()[:2],"big") % 5 for r in rows])
    pred = np.zeros(len(rows))
    with threadpool_limits(limits=1):
        for k in range(5):
            train, test = fold != k, fold == k
            vec = DictVectorizer()
            x = vec.fit_transform([d for d, t in zip(features, train) if t])
            z = vec.transform([d for d, t in zip(features, test) if t])
            model = LogisticRegression(C=.1, solver="liblinear", max_iter=500, random_state=0)
            model.fit(x, y[train])
            pred[test] = model.predict_proba(z)[:,1]
    return pred


def compare(rows, pred, selected, condition, label):
    ix = np.asarray(selected, dtype=bool)
    yes = ix & np.asarray(condition, dtype=bool)
    no = ix & ~np.asarray(condition, dtype=bool)
    y = np.asarray([r["win"] for r in rows])
    residual = y-pred
    games = np.asarray([r["game"] for r in rows])
    turns = np.asarray([r["turn"] for r in rows])
    out = dict(context=label)
    for tag, mask in (("present",yes),("absent",no)):
        out[tag+"_casts"] = int(mask.sum())
        out[tag+"_games"] = len(set(games[mask]))
        out[tag+"_wr"] = round(float(y[mask].mean()),6) if mask.any() else ""
        out[tag+"_turn"] = round(float(turns[mask].mean()),3) if mask.any() else ""
    if min(out["present_games"],out["absent_games"]) < 20:
        return dict(out, residual_difference="", lower_95="", upper_95="")
    ma, mb = residual[yes].mean(), residual[no].mean()
    _, gi = np.unique(games[ix],return_inverse=True)
    ia = yes[ix]
    vals = residual[ix]
    ng = len(set(games[ix]))
    influence = np.bincount(gi[ia],weights=(vals[ia]-ma)/ia.sum(),minlength=ng)
    influence += np.bincount(gi[~ia],weights=-(vals[~ia]-mb)/(~ia).sum(),minlength=ng)
    se = np.sqrt((influence**2).sum()*ng/(ng-1))
    return dict(out, residual_difference=round(float(ma-mb),6),
                lower_95=round(float(ma-mb-1.96*se),6),
                upper_95=round(float(ma-mb+1.96*se),6))


def write(path, records):
    with path.open("w",newline="",encoding="utf8") as f:
        writer = csv.DictWriter(f,fieldnames=list(records[0]))
        writer.writeheader()
        writer.writerows(records)


def main():
    p = argparse.ArgumentParser()
    p.add_argument("run",type=Path)
    p.add_argument("output",type=Path)
    a = p.parse_args()
    registry = build_registry()
    rows = read_rows(a.run,registry)
    pred = oof(rows)
    commander = [r["commander"] for r in rows]
    results = []
    for kind in ("all spells","creature spells"):
        for colour in COLOURS + "C":
            selected = [(kind=="all spells" or "Creature" in registry[r["card"]]["types"])
                        and (colour in registry[r["card"]]["colors"] if colour!="C"
                             else not registry[r["card"]]["colors"]) for r in rows]
            results.append(compare(rows,pred,selected,commander,kind+" / "+colour+" / commander present"))
    creatures = sorted(n for n,v in registry.items() if "Creature" in v["types"] and n != CMD)
    for name in creatures:
        results.append(compare(rows,pred,[r["card"]==name for r in rows],commander,
                               "creature cast: "+name+" / commander present"))
    for colour in COLOURS:
        results.append(compare(rows,pred,[r["card"]==CMD for r in rows],
            [r["board_colours"][colour]>0 for r in rows],
            "commander cast / "+colour+" creature already on board"))
    a.output.mkdir(parents=True,exist_ok=False)
    write(a.output/"color_contexts.csv",results)
    (a.output/"registry.json").write_text(json.dumps(registry,indent=2,ensure_ascii=False)+"\n")
    print(f"{len(rows)} first casts, {len(creatures)} noncommander creatures")
    for r in results[:12]:
        print(r)
if __name__ == "__main__":
    main()
