"""Balanced three-card exploratory swaps. N500 is explicitly authorised."""
import argparse
import csv
import gzip
import hashlib
import json
import random
from collections import Counter, defaultdict
from pathlib import Path
from unittest.mock import patch

from .audit import HERE
from .pool_review import zones, data, legal_deck, GC
from .rules import spell_type
from .run_pool import readiness, observations
from .throughput_pilot import ThroughputPilot, NEW
from . import run_b3
import schedule

CANDIDATES = [
    "Inspired Ultimatum", "Alisaie Leveilleur", "Hermes, Overseer of Elpis",
    "Kwain, Itinerant Meddler", "Naru Meha, Master Wizard", "Savage Beating",
    "Whirlwind of Thought", "Counterspell", "Fierce Guardianship", "Akroma's Will",
    "Mnemonic Deluge", "Storm of Souls", "Intuition", "World at War",
    "Baral, Chief of Compliance", "Flashback", "Stenn, Paranoid Partisan",
    "Talrand, Sky Summoner", "Monastery Mentor", "Third Path Iconoclast",
    "Irenicus's Vile Duplication", "Spark Double", "Sakashima the Impostor",
    "Quantum Misalignment", "Flow State", "Expressive Iteration",
]


def plan(seed):
    z = zones()
    main = z["Maindeck"]
    d = dict(data())
    d.update(json.loads((HERE / "throughput_oracle.json").read_text()))
    assert len(set(CANDIDATES)) == len(CANDIDATES)
    assert not set(CANDIDATES) & set(main)
    assert legal_deck(main)
    for n in CANDIDATES:
        assert n in d and d[n]["legalities"]["commander"] == "legal"
        assert not set(d[n]["color_identity"]) - set("WUR")
    rng = random.Random(seed)
    order = CANDIDATES[:]
    rng.shuffle(order)
    eligible = [n for n in main if "Land" not in spell_type(d[n]).split()
                and not any(n == m for m in ("Sea Gate Restoration", "Sink into Stupor", "Valakut Awakening"))]
    removed_counts = Counter()
    variants = []
    for i in range(len(order)):
        incoming = [order[i], order[(i+1) % len(order)], order[(i+7) % len(order)]]
        # Balanced random nonland removals; preserve mana and B3 legality.
        for _ in range(1000):
            shuffled = eligible[:]
            rng.shuffle(shuffled)
            shuffled.sort(key=lambda n: removed_counts[n])
            forced = []
            excess = len((set(main) | set(incoming)) & GC) - 3
            if excess > 0:
                forced = [n for n in shuffled if n in GC][:excess]
            removed = forced + [n for n in shuffled if n not in forced][:3-len(forced)]
            cards = [n for n in main if n not in removed] + incoming
            if len(removed) == 3 and legal_deck(cards):
                break
        else:
            raise ValueError("No legal variant")
        removed_counts.update(removed)
        variants.append(dict(id=i, added=incoming, removed=removed,
            sha256=hashlib.sha256(json.dumps(sorted(cards)).encode()).hexdigest()))
    assert set(Counter(n for v in variants for n in v["added"]).values()) == {3}
    return z, variants


def run_variant(args):
    import os
    out, v, z, seed, games = args
    main = [n for n in z["Maindeck"] if n not in v["removed"]] + v["added"]
    deck = dict(z, Maindeck=main)
    shard = out / ("variant-%02d.jsonl.gz" % v["id"])
    temp = shard.with_suffix(".tmp")
    with gzip.open(temp, "wt") as f, patch.object(run_b3, "deck", return_value=deck):
        for j in range(games):
            g = run_b3.game(seed+j, j % 4, ThroughputPilot)
            seen = observations(g, set(main) | set(z["Commander"]))
            record = dict(variant=v["id"], seed=seed+j, seat=j % 4,
                pod=schedule.pod_for_game(seed+j, 0, "balanced")[1:],
                outcome=g["outcome"], **{k:sorted(s) for k,s in seen.items()})
            f.write(json.dumps(record, separators=(",", ":"))+"\n")
    os.replace(temp, shard)
    return v["id"]


def execute(out, seed, selection_seed, games):
    from concurrent.futures import ProcessPoolExecutor, as_completed
    if games != 500 or not readiness()["ready"]:
        raise ValueError("Requires N500 and successful baseline preflight")
    z, variants = plan(selection_seed)
    out.mkdir(parents=True, exist_ok=False)
    manifest = dict(games_per_variant=games, seed=seed, selection_seed=selection_seed,
        candidates=CANDIDATES, variants=variants, baseline=z["Maindeck"],
        design="three nonland swaps, 3 appearances per incoming card, paired seeds",
        pilot="ThroughputPilot", source_hashes={p.name:hashlib.sha256(p.read_bytes()).hexdigest()
            for p in sorted(HERE.glob("*.py"))} | {
            "throughput_oracle.json": hashlib.sha256((HERE/"throughput_oracle.json").read_bytes()).hexdigest()},
        opponents="B3 calibrated balanced", status="running")
    mf = out / "manifest.json"
    mf.write_text(json.dumps(manifest, indent=2))
    with ProcessPoolExecutor(max_workers=6) as pool:
        futures = [pool.submit(run_variant, (out, v, z, seed, games)) for v in variants]
        for i, future in enumerate(as_completed(futures), 1):
            print(f"Completed {i}/{len(variants)} (variant {future.result()})", flush=True)
    with (out/"games.jsonl.gz").open("wb") as dest:
        for v in variants:
            shard = out / ("variant-%02d.jsonl.gz" % v["id"])
            dest.write(shard.read_bytes())
    manifest["status"] = "finished"
    mf.write_text(json.dumps(manifest, indent=2))


def analyse(out, bootstrap=60):
    import numpy as np
    from scipy.sparse import csr_matrix
    from scipy.optimize import minimize
    from scipy.special import expit
    m = json.loads((out/"manifest.json").read_text())
    assert m["status"] == "finished"
    variants = m["variants"]
    base = set(m["baseline"])
    names = sorted(base | set(CANDIDATES) | {"Gandalf, Party Guest"})
    idx = {n:i for i,n in enumerate(names)}
    counts = {n:{k:[0,0] for k in ("drawn","played","t4")} for n in names}
    groups = defaultdict(lambda:[0,0])
    excluded = Counter()
    seen = set()
    with gzip.open(out/"games.jsonl.gz","rt") as f:
        for line in f:
            g=json.loads(line)
            key=(g["variant"],g["seed"])
            assert key not in seen
            seen.add(key)
            if g["outcome"] not in ("win","loss","draw"):
                excluded[g["outcome"]]+=1
                continue
            win=int(g["outcome"]=="win")
            for kind in ("drawn","played","t4"):
                for n in g[kind]:
                    counts[n][kind][0]+=1
                    counts[n][kind][1]+=win
            groups[(g["variant"],g["seed"],g["seat"],tuple(sorted(g["pod"])))][0]+=1
            groups[(g["variant"],g["seed"],g["seat"],tuple(sorted(g["pod"])))][1]+=win
    assert len(seen)==len(variants)*m["games_per_variant"]
    # One row per variant and seed. Same seed is resampled jointly in all arms.
    keys=list(groups)
    seats=sorted({k[2] for k in keys}); pods=sorted({k[3] for k in keys})
    nuisance=[("seat",s) for s in seats[1:]]+[("pod",p) for p in pods[1:]]
    ni={k:len(names)+i for i,k in enumerate(nuisance)}
    rr=[];cc=[];vv=[]
    for row,(v,seed,seat,pod) in enumerate(keys):
        var=variants[v]
        for n in var["removed"]+var["added"]:
            rr.append(row);cc.append(idx[n]);vv.append(-1 if n in base else 1)
        for k in (("seat",seat),("pod",pod)):
            if k in ni:
                rr.append(row);cc.append(ni[k]);vv.append(1)
    X=csr_matrix((vv,(rr,cc)),shape=(len(keys),len(names)+len(nuisance)),dtype=float)
    N=np.array([groups[k][0] for k in keys],float)
    W=np.array([groups[k][1] for k in keys],float)
    penalty=4.0
    def fit(weights, start=None):
        n=N*weights; w=W*weights
        def objective(z):
            eta=z[0]+X@z[1:]
            loss=np.sum(n*np.logaddexp(0,eta)-w*eta)+penalty*np.dot(z[1:],z[1:])/2
            d=n*expit(eta)-w
            return loss,np.r_[d.sum(),X.T@d+penalty*z[1:]]
        opt=minimize(objective,np.zeros(X.shape[1]+1) if start is None else start,
                     jac=True,method="L-BFGS-B",options={"maxiter":500,"ftol":1e-10})
        if not opt.success: raise RuntimeError(opt.message)
        return opt.x
    z=fit(np.ones(len(keys)))
    seeds=sorted({k[1] for k in keys}); seed_idx={s:i for i,s in enumerate(seeds)}
    index=np.array([seed_idx[k[1]] for k in keys])
    rng=np.random.default_rng(20261231)
    samples=[]
    def effect(z):
        return 100*(expit(z[0]+z[1:1+len(names)])-expit(z[0]))
    for _ in range(bootstrap):
        w=rng.multinomial(len(seeds),np.full(len(seeds),1/len(seeds)))
        samples.append(effect(fit(w[index],z)))
    lo,hi=np.percentile(samples,[2.5,97.5],axis=0)
    effects=effect(z)
    rows=[]
    for i,n in enumerate(names):
        changes=sum(n in v["added"] or n in v["removed"] for v in variants)
        r=dict(card=n,origin="main" if n in base else "candidate",variant_changes=changes,
               log_odds=float(z[i+1]) if changes else "",
               model_pp=float(effects[i]) if changes else "",
               stability_lo_pp=float(lo[i]) if changes else "",
               stability_hi_pp=float(hi[i]) if changes else "")
        for k,(num,win) in counts[n].items():
            r[k+"_n"]=num;r[k+"_wins"]=win;r[k+"_wr"]=100*win/num if num else ""
        rows.append(r)
    with (out/"cards.csv").open("w",newline="") as f:
        w=csv.DictWriter(f,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)
    (out/"regression.json").write_text(json.dumps(dict(penalty=penalty,bootstrap=bootstrap,
        bootstrap_unit="shared seed",reference_probability=float(expit(z[0])),
        valid=int(N.sum()),excluded=dict(excluded),
        warning="Regularised relative composition associations, not causal individual effects. "
        "Intervals describe stability; three swaps can interact."),indent=2))


if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("--execute",action="store_true")
    p.add_argument("--analyse",action="store_true")
    p.add_argument("--out",type=Path,required=True)
    p.add_argument("--seed",type=int,default=997000)
    p.add_argument("--selection-seed",type=int,default=20261231)
    a=p.parse_args()
    if a.analyse: analyse(a.out)
    elif a.execute: execute(a.out,a.seed,a.selection_seed,500)
    else: print(json.dumps(plan(a.selection_seed)[1],indent=2))
