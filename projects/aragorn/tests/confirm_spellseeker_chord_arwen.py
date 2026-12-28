"""Fresh-seed confirmation of Chord and Aragorn and Arwen against V0."""
import argparse
import csv
import gzip
import hashlib
import json
from collections import Counter
from multiprocessing import Pool
from pathlib import Path

from run_spellseeker_factorial import ROOT, plan, task, paired, check_pool
from simulation_fingerprint import model_fingerprint, run_fingerprint

N=2000
START=2071000000

def main(source,out):
    prior=json.loads((source/"run.json").read_text())
    for name,sha in prior["model"]["sources"].items():
        if hashlib.sha256((ROOT/name).read_bytes()).hexdigest()!=sha:
            raise ValueError("Pilot source changed: "+name)
    ref,all_versions=plan()
    if ref!=prior["reference_deck"]:raise ValueError("Reference changed")
    labels=("V0","V2a+V3a")
    selected=[next(v for v in all_versions if v["label"]==label) for label in labels]
    assert set(selected[1]["removed"])=={"Torens, Fist of the Angels","Welcoming Vampire"}
    assert set(selected[1]["added"])=={"Chord of Calling","Aragorn and Arwen, Wed"}
    assert selected[0]["id"]>=0 and selected[1]["id"]>=0
    validation=check_pool(ROOT,selected[1]["added"],
        ["tools/card_rules_registry.json","projects/aragorn/pilot_validation.json"])
    if not validation["ready"]:raise RuntimeError(json.dumps(validation))
    settings=dict(method="fresh-seed final combination vs V0",games=N,seed_start=START,
                  selection="Chord for Torens; Aragorn and Arwen for Welcoming Vampire")
    model=model_fingerprint(ROOT,"aragorn","projects/aragorn/aragorn_policy.py","B4",settings)
    m=dict(status="running",settings=settings,model=model,validation=validation,
           reference_deck=ref,versions=selected,results=[],
           run_sha256=run_fingerprint(model["model_sha256"],selected,dict(start=START,count=N),settings))
    out.mkdir(parents=True,exist_ok=False)
    def save():(out/"run.json").write_text(json.dumps(m,ensure_ascii=False,indent=2)+"\n")
    save();data={}
    try:
        with Pool(12) as pool,gzip.open(out/"outcomes.csv.gz","wt",newline="",encoding="utf8") as f:
            w=csv.writer(f);w.writerow(["version","seed_index","outcome","route"])
            for v in selected:
                d={}
                for j,r in enumerate(pool.imap(task,(("B4",v,START+k) for k in range(N)),chunksize=1)):
                    o=r["outcome"]
                    if o not in ("win","loss","draw","limit"):raise RuntimeError(r.get("error"))
                    d[j]=o;w.writerow([v["label"],j,o,r.get("route","")])
                if len(d)!=N:raise ValueError("Missing games")
                data[v["label"]]=d
                row=dict(label=v["label"],outcomes=dict(Counter(d.values())))
                if v["label"]!= "V0":
                    row["paired"]=paired((d[j],data["V0"][j]) for j in range(N))
                m["results"].append(row);f.flush();save();print(row,flush=True)
        m["status"]="finished"
    except BaseException:
        m["status"]="interrupted";raise
    finally:save()

if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("--source",type=Path,required=True)
    p.add_argument("--out",type=Path,required=True);a=p.parse_args();main(a.source,a.out)
