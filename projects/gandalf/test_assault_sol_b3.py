"""Confirmed V4 B3 matched swaps. Plan by default, execute only with --execute."""
import argparse
import csv
import gzip
import hashlib
import json
import math
import time
from collections import Counter, defaultdict
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
from unittest.mock import patch

from . import run_b3
from .assault_pilot import AssaultPilot, ASSAULT
from .audit import HERE, ROOT
from .cut_protection import eligible_cuts
from .pool_review import legal_deck
from .run_confirmed_v4_b4 import main_deck
from .run_sequential_v3 import paired
from .run_pool import observations

SEED = 37000000
CUTS = ["Kitsa, Otterball Elite", "Mana Sculpt", "Relic of Legends"]
INCOMING = [ASSAULT, "Sol Ring"]
N = 300

def decks():
    base = main_deck()
    assert set(CUTS) <= set(eligible_cuts(base))
    assert not set(INCOMING) & set(base)
    result = {"baseline": base}
    for j, incoming in enumerate(INCOMING):
        for i, cut in enumerate(CUTS):
            result[f"{'assault' if j == 0 else 'sol'}-{i+1}"] = [
                incoming if c == cut else c for c in base]
    assert all(legal_deck(d) for d in result.values())
    return result

def play(args):
    label, deck, start, end, diagnostic = args
    rows, logs = [], []
    with patch.object(run_b3, "deck", return_value={"Maindeck": deck}):
        for i in range(start, end):
            g = run_b3.game(SEED+i, i % 4, AssaultPilot)
            seen = observations(g, set(deck))
            tutor, tutor_events = set(), []
            for e in g["events"]:
                if e.get("event") == "access" and e.get("source_kind") == "tutor":
                    tutor.add(e["card"])
                    tutor_events.append({k:e.get(k) for k in ("card","source","own_turn")})
            rows.append(dict(seed=SEED+i, seat=i%4, outcome=g["outcome"], round=g["round"],
                **{k:sorted(v) for k,v in seen.items()}, tutored=sorted(tutor),
                tutor_events=tutor_events))
            if diagnostic:
                logs.append(dict(arm=label, seed=SEED+i, outcome=g["outcome"],
                    events=[e for e in g["events"] if e.get("card") in INCOMING
                        or e.get("event") in ("assault_resolved",)]))
    return label, rows, logs

def dump(path, obj):
    path.write_text(json.dumps(obj, indent=2, ensure_ascii=False)+"\n")

def interval(n,w):
    if not n: return None, None, None
    z=1.96; p=w/n; den=1+z*z/n
    c=(p+z*z/(2*n))/den
    h=z*math.sqrt(p*(1-p)/n+z*z/(4*n*n))/den
    return 100*p, 100*(c-h), 100*(c+h)

def card_table(out, arms, lists):
    counts=defaultdict(lambda: defaultdict(lambda:[0,0]))
    for label, rows in arms.items():
        for row in rows:
            if row["outcome"] not in ("win","loss","draw"): continue
            for card in lists[label]:
                counts[card]["overall"][0]+=1
                counts[card]["overall"][1]+=row["outcome"]=="win"
            for metric in ("drawn","played","t4","tutored"):
                for card in row[metric]:
                    counts[card][metric][0]+=1
                    counts[card][metric][1]+=row["outcome"]=="win"
    records=[]
    for card in sorted(set().union(*map(set, lists.values())) | {"Gandalf, Party Guest"}):
        r={"card":card, "origin":"Commander" if card=="Gandalf, Party Guest" else
           "Main" if card in lists["baseline"] else "IN"}
        for k in ("overall","drawn","played","t4","tutored"):
            n,w=counts[card][k]; wr,lo,hi=interval(n,w)
            r.update({k+"_n":n,k+"_wins":w,k+"_wr":wr,k+"_lo":lo,k+"_hi":hi})
        records.append(r)
    for k in ("drawn","played","t4"):
        ranked=sorted((r[k+"_wr"] for r in records if r[k+"_n"]>=20),reverse=True)
        rank={}
        for i,v in enumerate(ranked,1): rank.setdefault(v,i)
        for r in records: r[k+"_rank"]=rank.get(r[k+"_wr"]) if r[k+"_n"]>=20 else None
    for r in records:
        rs=[r[k+"_rank"] for k in ("drawn","played","t4")]
        r["rank_sum"]=sum(rs) if all(rs) else None
    with (out/"cards.csv").open("w",newline="") as f:
        w=csv.DictWriter(f,fieldnames=list(records[0]));w.writeheader();w.writerows(records)
    return records

def main():
    ap=argparse.ArgumentParser()
    ap.add_argument("--execute",action="store_true")
    ap.add_argument("--out",type=Path,default=HERE/"results/v4-b3-assault-sol-ring-n300")
    a=ap.parse_args()
    lists=decks()
    if not a.execute:
        print(json.dumps(dict(bracket="B3",cuts=CUTS,incoming=INCOMING,
            maximum_games=2112,arms=list(lists)),indent=2)); return
    from tools.pool_readiness import check_pool
    registries=["projects/gandalf/"+s for s in ["pilot_validation.json","pool_validation.json",
        "fixed_baseline_validation.json","confirmed_v3/validation.json","confirmed_v4/validation.json",
        "assault_validation.json"]]
    gate=check_pool(ROOT, sorted(set().union(*map(set, lists.values())))+["Gandalf, Party Guest"], registries)
    if not gate["ready"]: raise RuntimeError(str(gate))
    a.out.mkdir(parents=True,exist_ok=False)
    files=["assault_pilot.py","confirmed_v4/deck.txt","confirmed_v4/manifest.json",
           "alpha_pilot.py","test_assault_sol_b3.py"]
    manifest=dict(bracket="B3",reference="confirmed_v4",seed=SEED,seat="i % 4",
        n=N,diagnostic_games=12,maximum_games=2112,cut_candidates=CUTS,lists=lists,
        pilot="AssaultPilot extends AlphaPilot",opponents="unchanged B3 calibrated",
        sha256={f:hashlib.sha256((HERE/f).read_bytes()).hexdigest() for f in files})
    dump(a.out/"run.json",manifest)
    t=time.monotonic()
    with ProcessPoolExecutor(max_workers=6) as pool:
        diag=list(pool.map(play,[(label,lists[label],1000,1006,True)
                                 for label in ("assault-1","sol-1")]))
        dump(a.out/"diagnostics.json",[e for _,_,logs in diag for e in logs])
        arms={k:[] for k in lists}
        for start,end in ((0,50),(50,300)):
            jobs=[(label,d,i,min(i+25,end),False) for label,d in lists.items()
                  for i in range(start,end,25)]
            for label,rows,_ in pool.map(play,jobs): arms[label].extend(rows)
            print(f"Completed {end} per arm in {time.monotonic()-t:.1f}s",flush=True)
    for label,rows in arms.items():
        with gzip.open(a.out/(label+".jsonl.gz"),"wt") as f:
            for row in rows: f.write(json.dumps(row,separators=(",",":"))+"\n")
    outcomes={k:dict(Counter(r["outcome"] for r in rows)) for k,rows in arms.items()}
    summary=dict(outcomes=outcomes,paired={k:paired(arms["baseline"],rows)
        for k,rows in arms.items() if k!="baseline"},actual_games=2112,
        seconds=time.monotonic()-t,status="complete",diagnostics_excluded=True)
    dump(a.out/"summary.json",summary)
    card_table(a.out,arms,lists)
    print(json.dumps(summary),flush=True)

if __name__=="__main__": main()
