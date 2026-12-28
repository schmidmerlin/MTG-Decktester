"""Test V0-based individual changes and compatible V2/V3 combinations."""
import argparse
import csv
import gzip
import json
from collections import Counter
from multiprocessing import Pool
from pathlib import Path

from run_spellseeker_all_nonlands import ROOT, inputs, task, adapter, check_pool, paired
from simulation_fingerprint import model_fingerprint, run_fingerprint

START=2061000000
N=500
V2={"a":"Chord of Calling","b":"Eldritch Evolution","c":"Nature's Will"}
V3={"a":"Welcoming Vampire","b":"Torens, Fist of the Angels","c":"Forth Eorlingas!"}
TOR="Torens, Fist of the Angels"
AR="Aragorn and Arwen, Wed"

def plan():
    _,ref,_=inputs()
    specs=[("V0",ref,None,None)]
    specs.append(("Town", (ref-{"Arcane Signet"})|{"Starting Town"},None,None))
    for k,n in V2.items():specs.append(("V2"+k,(ref-{TOR})|{n},None,None))
    for k,n in V3.items():specs.append(("V3"+k,(ref-{n})|{AR},None,None))
    for a,n in V2.items():
        for b,old in V3.items():
            if old==TOR:continue
            specs.append(("V2"+a+"+V3"+b,(ref-{TOR,old})|{n,AR},"V2"+a,"V3"+b))
    versions=[]
    for i,(label,deck,a,b) in enumerate(specs):
        assert len(deck)==99 and len(set(deck))==99
        versions.append(dict(id=i,label=label,removed=sorted(ref-deck),added=sorted(deck-ref),
            lands=sum(bool(adapter.base.is_land(x)) for x in deck),component2=a,component3=b))
    assert len(versions)==14
    return sorted(ref),versions

def main(out):
    import branch_card_rules
    branch_card_rules.install()
    ref,versions=plan()
    names=sorted({x for v in versions for x in v["added"]+v["removed"]})
    check=check_pool(ROOT,names,["tools/card_rules_registry.json","projects/aragorn/pilot_validation.json"])
    if not check["ready"]:raise RuntimeError(json.dumps(check))
    settings=dict(method="V0 singles and compatible V2/V3 factorial",games=N,seed_start=START,
        excluded="V2 and V3b both remove Torens; no second replacement specified")
    model=model_fingerprint(ROOT,"aragorn","projects/aragorn/aragorn_policy.py","B4",settings)
    manifest=dict(status="running",settings=settings,model=model,validation=check,
        reference_deck=ref,versions=versions,results=[],
        run_sha256=run_fingerprint(model["model_sha256"],versions,dict(start=START,count=N),settings))
    out.mkdir(parents=True,exist_ok=False)
    def save():(out/"run.json").write_text(json.dumps(manifest,ensure_ascii=False,indent=2)+"\n")
    save();results={}
    try:
        with Pool(12) as pool,gzip.open(out/"outcomes.csv.gz","wt",newline="",encoding="utf8") as f:
            w=csv.writer(f);w.writerow(["version","seed_index","outcome","route"])
            for v in versions:
                data={}
                for j,r in enumerate(pool.imap(task,(("B4",v,START+j) for j in range(N)),chunksize=1)):
                    if r["outcome"] not in ("win","loss","draw","limit"):raise RuntimeError(r.get("error"))
                    data[j]=r["outcome"];w.writerow([v["label"],j,r["outcome"],r.get("route","")])
                results[v["label"]]=data
                r=dict(label=v["label"],outcomes=dict(Counter(data.values())))
                if v["label"]!="V0":
                    r["vs_v0"]=paired((data[j],results["V0"][j]) for j in range(N))
                if v["component2"]:
                    for key in ("component2","component3"):
                        target=v[key]
                        r["vs_"+target]=paired((data[j],results[target][j]) for j in range(N))
                manifest["results"].append(r);f.flush();save()
                print(v["label"],r["outcomes"],flush=True)
        manifest["status"]="finished"
    except BaseException:
        manifest["status"]="interrupted";raise
    finally:save()

if __name__=="__main__":
    a=argparse.ArgumentParser();a.add_argument("--out",type=Path,required=True);main(a.parse_args().out)
