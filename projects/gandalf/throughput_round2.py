"""Promote the ten highest Drawn WR candidates and re-explore a reduced pool."""
import argparse
import csv
import hashlib
import json
import random
from collections import Counter
from fractions import Fraction
from pathlib import Path
from unittest.mock import patch

from .audit import HERE
from .pool_review import data, zones, legal_deck, GC
from .land_pilot import MODAL_LANDS
from .rules import spell_type
from . import throughput_swap as runner
from .throughput_loop_policy import LoopSafePilot

SOURCE = HERE / "results/throughput-b3-n500"
REFERENCE = HERE / "throughput_round2_reference.json"


def reference():
    m = json.loads((SOURCE/"manifest.json").read_text())
    with (SOURCE/"cards.csv").open(newline="") as f:
        stats = {r["card"]: r for r in csv.DictReader(f)}
    d = data() | json.loads((HERE/"throughput_oracle.json").read_text())
    main = m["baseline"]
    pool = m["candidates"]
    def eligible(n):
        return ("Land" not in spell_type(d[n]).split() and n not in MODAL_LANDS
                and int(stats[n]["drawn_n"]) >= 200)
    def score(n):
        r = stats[n]
        return Fraction(int(r["drawn_wins"]), int(r["drawn_n"]))
    out = sorted((n for n in main if eligible(n)), key=lambda n:(score(n),n))[:10]
    promoted = sorted((n for n in pool if eligible(n) and int(stats[n]["drawn_n"]) >= 300),
                      key=lambda n:(-score(n),n))[:10]
    updated = [n for n in main if n not in out] + promoted
    remaining = [n for n in pool if n not in promoted]
    cut = sorted(remaining, key=lambda n:(score(n),n))[:4]
    testpool = [n for n in remaining if n not in cut] + out
    if len(out) != 10 or len(promoted) != 10 or not legal_deck(updated):
        raise ValueError("Requested rank-based replacement is not legal")
    assert len(set(testpool)) == len(testpool) and not set(updated) & set(testpool)
    def evidence(names):
        return [dict(card=n, drawn_n=int(stats[n]["drawn_n"]),
                     drawn_wr=float(score(n)*100)) for n in names]
    return dict(source="throughput-b3-n500", ranking="Drawn wins / Drawn N",
        promoted=evidence(promoted), removed=evidence(out), cut_candidates=evidence(cut),
        main=updated, pool=testpool,
        note="Nonlands only, including exclusion of modal lands. Active deck file unchanged.")


def plan(seed):
    ref = json.loads(REFERENCE.read_text())
    z = dict(zones(), Maindeck=ref["main"])
    pool = ref["pool"]
    d = data() | json.loads((HERE/"throughput_oracle.json").read_text())
    rng = random.Random(seed)
    order = pool[:]
    rng.shuffle(order)
    eligible = [n for n in z["Maindeck"] if "Land" not in spell_type(d[n]).split()
                and n not in MODAL_LANDS]
    counts = Counter()
    variants = []
    for i in range(len(order)):
        added = [order[i], order[(i+1)%len(order)], order[(i+7)%len(order)]]
        for _ in range(1000):
            opts = eligible[:]
            rng.shuffle(opts)
            opts.sort(key=lambda n:counts[n])
            excess = max(0, len((set(z["Maindeck"])|set(added)) & GC)-3)
            forced = [n for n in opts if n in GC][:excess]
            removed = forced + [n for n in opts if n not in forced][:3-len(forced)]
            main = [n for n in z["Maindeck"] if n not in removed] + added
            if len(removed) == 3 and legal_deck(main):
                break
        else:
            raise ValueError("No legal three-swap variant")
        counts.update(removed)
        variants.append(dict(id=i, added=added, removed=removed,
            sha256=hashlib.sha256(json.dumps(sorted(main)).encode()).hexdigest()))
    assert set(Counter(n for v in variants for n in v["added"]).values()) == {3}
    return z, variants


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--prepare",action="store_true")
    p.add_argument("--execute",action="store_true")
    p.add_argument("--analyse",action="store_true")
    p.add_argument("--out",type=Path,default=HERE/"results/throughput-b3-round2-c4-safe-n500")
    p.add_argument("--seed",type=int,default=1000000)
    p.add_argument("--selection-seed",type=int,default=20270101)
    a=p.parse_args()
    if a.prepare:
        ref=reference()
        if REFERENCE.exists():
            if json.loads(REFERENCE.read_text()) != ref:
                raise ValueError("Existing reference differs")
        else:
            REFERENCE.write_text(json.dumps(ref,indent=2,ensure_ascii=False)+"\n")
        print(json.dumps({k:ref[k] for k in ("promoted","removed","cut_candidates")},indent=2))
        return
    ref=json.loads(REFERENCE.read_text())
    if ref != reference():
        raise ValueError("Reference does not match source")
    with patch.object(runner,"CANDIDATES",ref["pool"]), patch.object(runner,"plan",plan):
        if a.execute:
            with patch.object(runner,"ThroughputPilot",LoopSafePilot):
                runner.execute(a.out,a.seed,a.selection_seed,500)
            import hashlib
            mf=a.out/"manifest.json"
            m=json.loads(mf.read_text())
            m["pilot"]="LoopSafePilot"
            m["reference_sha256"]=hashlib.sha256(REFERENCE.read_bytes()).hexdigest()
            mf.write_text(json.dumps(m,indent=2))
        elif a.analyse:
            runner.analyse(a.out)
        else:
            print(json.dumps(plan(a.selection_seed)[1],indent=2))


if __name__ == "__main__":
    main()
