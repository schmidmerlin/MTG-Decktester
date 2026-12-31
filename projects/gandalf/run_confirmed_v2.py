"""Confirmed Gandalf list and budgeted B3 single-swap matrix."""
import argparse
import gzip
import hashlib
import json
from concurrent.futures import ProcessPoolExecutor, as_completed
from pathlib import Path
from .audit import HERE
from .run_fixed_baseline import reference
from .pool_review import legal_deck
from . import run_sequential_expropriate as sim

SWAPS = {"Izzet Signet":"Approach of the Second Sun",
         "Archmage Emeritus":"Unexpected Windfall"}
IN = ["Mnemonic Deluge", "Intuition", "Inspired Ultimatum", "World at War",
      "Dragonstorm", "Sakashima the Impostor", "Mana Drain",
      "Expressive Iteration", "Expropriate"]
OUT = ["Ral, Monsoon Mage", "Talisman of Progress", "Urza's Ruinous Blast",
       "Talisman of Creativity", "Gogo, Master of Mimicry"]
SEED = 28800000

def base():
    old=reference()
    assert set(SWAPS) <= set(old) and not set(SWAPS.values()) & set(old)
    main=[SWAPS.get(n,n) for n in old]
    assert legal_deck(main) and "Arcane Signet" in main
    for n in IN:
        assert n not in main
        for c in OUT:
            assert c in main and legal_deck([n if x==c else x for x in main])
    return main

def load_rows(path):
    with gzip.open(path,"rt") as f:
        return [json.loads(line) for line in f]

def run_arm(args):
    out,label,main=args
    sim.SEED=SEED
    sim.arm(out,label,main)
    return label

def run(out, execute=False):
    main=base()
    confirmed=HERE/"confirmed_v2"
    confirmed.mkdir(exist_ok=True)
    deck="[Commander]\n1 Gandalf, Party Guest\n\n[Maindeck]\n"+"".join("1 "+n+"\n" for n in main)+"\n[Testboard]\n"
    (confirmed/"deck.txt").write_text(deck)
    (confirmed/"manifest.json").write_text(json.dumps(dict(version="confirmed_v2",
        parent="Alpha fixed-four reference", confirmed_swaps=SWAPS,
        protected=["Arcane Signet"], incoming=IN, outgoing=OUT,
        deck_sha256=hashlib.sha256(deck.encode()).hexdigest()),indent=2)+"\n")
    plan=dict(bracket="B3",n_per_arm=500,seed=SEED,arms=len(IN)*len(OUT),
              total_with_reference=(1+len(IN)*len(OUT))*500, budget=5000,
              incoming=IN,outgoing=OUT,reference=main,
              scope="One-for-one, same seeds and seats; protected Arcane Signet",
              status="planned")
    if not execute:
        print(json.dumps(plan,indent=2)); return
    out.mkdir(parents=True,exist_ok=False)
    mf=out/"manifest.json"
    def save(): mf.write_text(json.dumps(plan,indent=2)+"\n")
    save()
    # One complete cut row fits the authorised aggregate ceiling.
    jobs=[("baseline",main)]+[(f"in-{i:02d}-out-00",[n if x==OUT[0] else x for x in main])
                             for i,n in enumerate(IN)]
    assert len(jobs)*500 <= plan["budget"]
    plan["executed_labels"]=[label for label,_ in jobs]
    plan["status"]="running"; save()
    with ProcessPoolExecutor(max_workers=5) as pool:
        futures=[pool.submit(run_arm,(out,label,m)) for label,m in jobs]
        for f in as_completed(futures):
            print("Completed",f.result(),flush=True)
    baseline=load_rows(out/"baseline.jsonl.gz")
    results=[]
    for i,n in enumerate(IN):
        label=f"in-{i:02d}-out-00"
        result=sim.compare(baseline,load_rows(out/(label+".jsonl.gz")))
        results.append(result|dict(incoming=n,outgoing=OUT[0],label=label))
    plan.update(status="partial matrix; autonomous budget exhausted",games=len(jobs)*500,
                completed=results,remaining_arms=len(IN)*(len(OUT)-1),
                remaining_games=len(IN)*(len(OUT)-1)*500)
    save()

if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("--out",type=Path,default=HERE/"results/confirmed-v2-b3-n500")
    p.add_argument("--execute",action="store_true")
    a=p.parse_args();run(a.out,a.execute)
