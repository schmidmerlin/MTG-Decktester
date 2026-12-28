"""Test the requested branches independently from V1."""
import argparse
import csv
import gzip
import json
from collections import Counter
from multiprocessing import Pool
from pathlib import Path

from run_spellseeker_all_nonlands import ROOT, adapter, inputs, task, check_pool, paired
from simulation_fingerprint import model_fingerprint, run_fingerprint

START=2051000000
GAMES=300

def plan():
    _,ref,_=inputs()
    v1=(ref-{"Fyndhorn Elves"})|{"Starting Town"}
    specs=[("Reference",ref),("V1",v1)]
    for label,inc,out in [
        ("V2a","Chord of Calling","Torens, Fist of the Angels"),
        ("V2b","Eldritch Evolution","Torens, Fist of the Angels"),
        ("V2c","Nature's Will","Torens, Fist of the Angels"),
        ("V3a","Aragorn and Arwen, Wed","Welcoming Vampire"),
        ("V3b","Aragorn and Arwen, Wed","Torens, Fist of the Angels"),
        ("V3c","Aragorn and Arwen, Wed","Forth Eorlingas!"),
    ]:
        assert out in v1 and inc not in v1
        specs.append((label,(v1-{out})|{inc}))
    result=[]
    for i,(label,deck) in enumerate(specs):
        assert len(deck)==99
        result.append(dict(id=i,label=label,removed=sorted(ref-deck),added=sorted(deck-ref),
                           lands=sum(bool(adapter.base.is_land(n)) for n in deck)))
    return sorted(ref),result

def main(out,workers):
    ref,variants=plan()
    validation=check_pool(ROOT,["Starting Town","Chord of Calling","Eldritch Evolution",
        "Nature's Will","Aragorn and Arwen, Wed","Spellseeker","Jeska's Will"],
        ["tools/card_rules_registry.json","projects/aragorn/pilot_validation.json"])
    if not validation["ready"]:raise RuntimeError(json.dumps(validation))
    settings=dict(method="independent branches from V1",games=GAMES,seed_start=START)
    model=model_fingerprint(ROOT,"aragorn","projects/aragorn/aragorn_policy.py","B4",settings)
    m=dict(status="running",reference_deck=ref,versions=variants,settings=settings,model=model,
           validation=validation,run_sha256=run_fingerprint(model["model_sha256"],variants,
               dict(start=START,count=GAMES),settings),results=[])
    out.mkdir(parents=True,exist_ok=False)
    def save():(out/"run.json").write_text(json.dumps(m,ensure_ascii=False,indent=2)+"\n")
    save();all_out={}
    try:
        with Pool(workers) as pool,gzip.open(out/"outcomes.csv.gz","wt",newline="") as f:
            w=csv.writer(f);w.writerow(["version","seed_index","outcome","route"])
            for v in variants:
                outcomes={}
                for j,r in enumerate(pool.imap(task,(("B4",v,START+j) for j in range(GAMES)),chunksize=1)):
                    if r["outcome"] not in ("win","loss","draw","limit"):raise RuntimeError(r.get("error"))
                    outcomes[j]=r["outcome"];w.writerow([v["label"],j,r["outcome"],r.get("route","")])
                all_out[v["label"]]=outcomes
                c=dict(outcomes=dict(Counter(outcomes.values())))
                if v["label"]!="Reference":
                    target="Reference" if v["label"]=="V1" else "V1"
                    c["vs_"+target]=paired((outcomes[j],all_out[target][j]) for j in range(GAMES))
                m["results"].append(dict(label=v["label"],**c));f.flush();save()
                print(v["label"],c,flush=True)
        m["status"]="finished"
    except BaseException:
        m["status"]="interrupted";raise
    finally:save()

if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("--out",type=Path,required=True);p.add_argument("--workers",type=int,default=12)
    a=p.parse_args()
    if not 1<=a.workers<=16:p.error("workers must be 1–16")
    main(a.out,a.workers)
