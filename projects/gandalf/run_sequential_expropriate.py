"""Gandalf Alpha sequential B3 swaps, with a hard aggregate game budget."""
import argparse
import csv
import gzip
import hashlib
import json
from collections import Counter
from pathlib import Path
from unittest.mock import patch

from .audit import HERE
from .alpha_pilot import AlphaPilot
from .pool_review import legal_deck, zones
from .run_fixed_baseline import reference
from .run_pool import observations
from . import run_b3

IN = ["Approach of the Second Sun", "Mnemonic Deluge", "Unexpected Windfall",
      "Intuition", "Inspired Ultimatum", "World at War", "Dragonstorm",
      "Sakashima the Impostor", "Mana Drain", "Expressive Iteration"]
OUT = ["Ral, Monsoon Mage", "Izzet Signet", "Archmage Emeritus",
       "Arcane Signet", "Talisman of Progress", "Urza's Ruinous Blast",
       "Talisman of Creativity", "Gogo, Master of Mimicry"]
N = 500
SEED = 28700000

def ordered():
    with (HERE / "results/nonland-rank-b3-b4/ranking.csv").open() as f:
        ranks = {r["card"]: int(r["b4_drawn_rank"]) for r in csv.DictReader(f) if r["b4_drawn_rank"]}
    return sorted(IN, key=lambda n: (ranks[n], n)) + ["Expropriate"], sorted(OUT, key=lambda n: (-ranks[n], n))

def arm(out, label, main):
    if not legal_deck(main):
        raise ValueError("Illegal deck: " + label)
    z = dict(zones(), Maindeck=main)
    rows = []
    stats = {n: {k: [0, 0] for k in ("drawn", "played", "t4")}
             for n in main + ["Gandalf, Party Guest"]}
    with gzip.open(out / (label + ".jsonl.gz"), "wt") as f, patch.object(run_b3, "deck", return_value=z):
        for j in range(N):
            g = run_b3.game(SEED+j, j % 4, AlphaPilot)
            seen = observations(g, set(stats))
            row = dict(seed=SEED+j, seat=j % 4, outcome=g["outcome"],
                       **{k: sorted(v) for k,v in seen.items()})
            f.write(json.dumps(row, separators=(",", ":"))+"\n")
            rows.append(row)
            if g["outcome"] in ("win", "loss", "draw"):
                for k, names in seen.items():
                    for name in names:
                        stats[name][k][0] += 1
                        stats[name][k][1] += g["outcome"] == "win"
    with (out / (label + "-cards.csv")).open("w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["card"] + [k+"_"+s for k in ("drawn", "played", "t4") for s in ("n","wins","wr")])
        for name, counts in stats.items():
            w.writerow([name]+[v for k in ("drawn","played","t4") for v in
                (counts[k][0], counts[k][1], 100*counts[k][1]/counts[k][0] if counts[k][0] else "")])
    return rows

def compare(base, trial):
    valid = ("win", "loss", "draw")
    pairs = [(a,b) for a,b in zip(base,trial) if a["outcome"] in valid and b["outcome"] in valid]
    gains = sum(a["outcome"] != "win" and b["outcome"] == "win" for a,b in pairs)
    losses = sum(a["outcome"] == "win" and b["outcome"] != "win" for a,b in pairs)
    return dict(paired_n=len(pairs), gained=gains, lost=losses,
                delta_pp=100*(gains-losses)/len(pairs) if pairs else None,
                outcomes=dict(Counter(r["outcome"] for r in trial)))

def run(out):
    ins, outs = ordered()
    main = reference()
    assert set(outs) <= set(main) and not set(ins) & set(main)
    out.mkdir(parents=True, exist_ok=False)
    report = dict(bracket="B3", n=N, seed=SEED, budget=5000, games=0,
                  incoming=ins, outgoing=outs, baseline=main, steps=[],
                  design="matched seeds and seats; accept positive paired point estimate; limits excluded",
                  status="running")
    manifest = out / "summary.json"
    def save():
        manifest.write_text(json.dumps(report, indent=2)+"\n")
    save()
    base = arm(out, "baseline", main)
    report["games"] += N
    save()
    for idx, (incoming, outgoing) in enumerate(zip(ins, outs)):
        if report["games"]+N > report["budget"]:
            report["status"] = "budget reached"
            break
        variant = [incoming if n == outgoing else n for n in main]
        label = "step-%02d" % (idx+1)
        trial = arm(out, label, variant)
        result = compare(base, trial)
        result.update(incoming=incoming, outgoing=outgoing, label=label)
        report["games"] += N
        report["steps"].append(result)
        print(json.dumps(result), flush=True)
        if result["delta_pp"] is None or result["delta_pp"] <= 0:
            report["status"] = "first non-improvement"
            save()
            break
        main, base = variant, trial
        report["last_improved_base"] = main
        save()
    else:
        report["status"] = "sequence exhausted"
    # Expropriate gets a separate N500 comparison against the current base
    # when it was not already tested in the sequence and budget permits.
    if not any(s["incoming"] == "Expropriate" for s in report["steps"]) and report["games"]+N <= 5000:
        outgoing = next((n for n in outs if n in main), None)
        if outgoing:
            variant = ["Expropriate" if n == outgoing else n for n in main]
            trial = arm(out, "expropriate", variant)
            report["expropriate"] = compare(base, trial) | dict(outgoing=outgoing)
            report["games"] += N
    report["final_base"] = main
    report["source_hashes"] = {p.name: hashlib.sha256(p.read_bytes()).hexdigest()
        for p in (HERE/"effects.py", HERE/"playable.py", HERE/"alpha_pilot.py",
                  HERE/"run_sequential_expropriate.py")}
    save()

if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("--out", type=Path, required=True)
    run(p.parse_args().out)
