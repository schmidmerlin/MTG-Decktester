"""One-for-one B3 random cuts, stopping at 300 natural/fetch draws per card."""
import argparse
import csv
import gzip
import hashlib
import json
import random
from collections import Counter
from concurrent.futures import ProcessPoolExecutor, as_completed
from pathlib import Path
from unittest.mock import patch

from .audit import HERE
from .pool_review import data, legal_deck, zones
from .rules import spell_type
from .land_pilot import MODAL_LANDS
from .run_pool import readiness, observations
from .throughput_loop_policy import LoopSafePilot
from . import run_b3

SOURCE = HERE / "results/throughput-b3-round2-c4-safe-n500/cards.csv"
REFERENCE = HERE / "fixed_swap_reference.json"


def design():
    ref = json.loads(REFERENCE.read_text())
    with SOURCE.open(newline="") as f:
        stats = {r["card"]: r for r in csv.DictReader(f)}
    d = data() | json.loads((HERE / "throughput_oracle.json").read_text())
    main = ref["main"]
    top = sorted(main, key=lambda n: (-float(stats[n]["drawn_wr"]), n))[:20]
    lands = [n for n in main if "Land" in spell_type(d[n]).split() or n in MODAL_LANDS]
    interaction = set(ref["proposed_protected_interaction"])
    eligible = [n for n in main if n not in set(top) | set(lands) | interaction]
    candidates = ref["remaining_pool"]
    assert len(eligible) == 32 and len(candidates) == 12
    for c in candidates:
        assert c not in main
        assert all(legal_deck([n for n in main if n != cut] + [c]) for cut in eligible)
    return dict(main=main, candidates=candidates, top20=top, lands=lands,
                interaction=sorted(interaction & set(main)), eligible=eligible,
                target_draws=300, seed_start=22000000,
                metric="natural and fetch access; tutor and bounce excluded")


def worker(args):
    out, spec, index, card = args
    rng = random.Random(804123 + index)
    z = zones()
    main = spec["main"]
    eligible = spec["eligible"]
    draws = games = 0
    path = out / ("candidate-%02d.jsonl.gz" % index)
    temp = path.with_suffix(".tmp")
    with gzip.open(temp, "wt") as f:
        while draws < spec["target_draws"]:
            cut = rng.choice(eligible)
            variant = [n for n in main if n != cut] + [card]
            seed = spec["seed_start"] + index * 100000 + games
            seat = games % 4
            with patch.object(run_b3, "deck", return_value=dict(z, Maindeck=variant)):
                game = run_b3.game(seed, seat, LoopSafePilot)
            seen = observations(game, set(variant) | set(z["Commander"]))
            draws += card in seen["drawn"]
            row = dict(seed=seed, seat=seat, cut=cut, outcome=game["outcome"],
                       **{k: sorted(v) for k, v in seen.items()})
            f.write(json.dumps(row, separators=(",", ":")) + "\n")
            games += 1
            if games >= 5000:
                raise RuntimeError("Safety limit reached before draw target")
    temp.replace(path)
    return dict(card=card, games=games, draws=draws)


def baseline(out, spec):
    z = dict(zones(), Maindeck=spec["main"])
    with gzip.open(out / "baseline.jsonl.gz", "wt") as f, patch.object(run_b3, "deck", return_value=z):
        for i in range(300):
            g = run_b3.game(24000000+i, i % 4, LoopSafePilot)
            seen = observations(g, set(z["Maindeck"]) | set(z["Commander"]))
            f.write(json.dumps(dict(seed=24000000+i, outcome=g["outcome"],
                **{k: sorted(v) for k,v in seen.items()}), separators=(",", ":")) + "\n")


def analyse(out, spec, completed):
    names = spec["main"] + [zones()["Commander"][0]] + spec["candidates"]
    stats = {n: {k: [0,0] for k in ("drawn","played","t4")} for n in names}
    outcomes = Counter()
    cuts = Counter()
    for path in sorted(out.glob("candidate-*.jsonl.gz")):
        with gzip.open(path, "rt") as f:
            for line in f:
                g = json.loads(line)
                outcomes[g["outcome"]] += 1
                cuts[g["cut"]] += 1
                for metric in ("drawn","played","t4"):
                    for n in g[metric]:
                        if n in stats:
                            stats[n][metric][0] += 1
                            stats[n][metric][1] += g["outcome"] == "win"
    with (out / "cards.csv").open("w", newline="") as f:
        w=csv.writer(f)
        w.writerow(["card","role","drawn_n","drawn_wins","drawn_wr","played_n","played_wins","played_wr","t4_n","t4_wins","t4_wr"])
        for n in names:
            row=[n,"candidate" if n in spec["candidates"] else "reference"]
            for k in ("drawn","played","t4"):
                count,wins=stats[n][k]
                row += [count,wins,100*wins/count if count else ""]
            w.writerow(row)
    return dict(outcomes=outcomes, cuts=cuts, candidates=completed)


def main():
    a=argparse.ArgumentParser()
    a.add_argument("--execute",action="store_true")
    a.add_argument("--out",type=Path,required=True)
    a.add_argument("--workers",type=int,default=6)
    args=a.parse_args()
    spec=design()
    if not args.execute:
        print(json.dumps(spec,indent=2))
        return
    if not readiness()["ready"]:
        raise RuntimeError("Preflight failed")
    args.out.mkdir(parents=True,exist_ok=False)
    spec["source_sha256"]={p.name:hashlib.sha256(p.read_bytes()).hexdigest()
                           for p in sorted(HERE.glob("*.py"))}
    spec["reference_sha256"]=hashlib.sha256(REFERENCE.read_bytes()).hexdigest()
    spec["oracle_sha256"]=hashlib.sha256((HERE/"throughput_oracle.json").read_bytes()).hexdigest()
    (args.out/"manifest.json").write_text(json.dumps(spec,indent=2)+"\n")
    baseline(args.out,spec)
    done=[]
    with ProcessPoolExecutor(max_workers=min(6,max(1,args.workers))) as pool:
        fs=[pool.submit(worker,(args.out,spec,i,c)) for i,c in enumerate(spec["candidates"])]
        for fut in as_completed(fs):
            done.append(fut.result())
            print(json.dumps(done[-1]),flush=True)
    result=analyse(args.out,spec,done)
    (args.out/"summary.json").write_text(json.dumps(result,indent=2)+"\n")
    print(json.dumps(result["outcomes"]),flush=True)


if __name__ == "__main__":
    main()
