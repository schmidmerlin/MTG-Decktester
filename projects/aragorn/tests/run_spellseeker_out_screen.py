"""Screen ten outgoing slots against five candidates, reusing the V0 factorial seeds."""
import argparse
import csv
import gzip
import hashlib
import json
from collections import Counter
from multiprocessing import Pool
from pathlib import Path

from run_spellseeker_factorial import ROOT, task, paired, check_pool, START, N, plan
from simulation_fingerprint import digest

OUTS=["Arcane Signet","Birds of Paradise","Adeline, Resplendent Cathar","Beregond of the Guard",
      "Green Sun's Zenith","Fyndhorn Elves","Esper Sentinel","The Queen of Dale",
      "Flare of Fortitude","Avacyn's Pilgrim"]
INS=["Aragorn and Arwen, Wed","Chord of Calling","Eldritch Evolution","Nature's Will","Elvish Spirit Guide"]

def main(source,out):
    m=json.loads((source/"run.json").read_text())
    if m["status"]!="finished" or m["settings"]["seed_start"]!=START or m["settings"]["games"]!=N:
        raise ValueError("Incompatible factorial cohort")
    for name,sha in m["model"]["sources"].items():
        if hashlib.sha256((ROOT/name).read_bytes()).hexdigest()!=sha:
            raise ValueError("Model source changed: "+name)
    ref,_=plan();ref=set(ref)
    if sorted(ref)!=m["reference_deck"] or not set(OUTS)<=ref or set(INS)&ref:
        raise ValueError("Incompatible reference or candidates")
    validation=check_pool(ROOT,INS,["tools/card_rules_registry.json","projects/aragorn/pilot_validation.json"])
    if not validation["ready"]:raise RuntimeError(json.dumps(validation))
    versions=[dict(id=i,label=f"S{i+1}",removed=[old],added=[new])
              for i,(new,old) in enumerate((a,b) for a in INS for b in OUTS)]
    out.mkdir(parents=True,exist_ok=False)
    data={}
    with gzip.open(source/"outcomes.csv.gz","rt",newline="") as f:
        for r in csv.DictReader(f):
            if r["version"]=="V0":data[int(r["seed_index"])]=r["outcome"]
    if set(data)!=set(range(N)):raise ValueError("Missing reference seeds")
    result=dict(status="running",source_run_sha256=m["run_sha256"],seed_start=START,games=N,
                reference_deck=sorted(ref),incoming=INS,outgoing=OUTS,versions=versions,
                validation=validation,results=[],model_sha256=m["model"]["model_sha256"])
    result["run_sha256"]=digest(dict(source=m["run_sha256"],versions=versions,games=N))
    def save():(out/"run.json").write_text(json.dumps(result,ensure_ascii=False,indent=2)+"\n")
    save()
    try:
        with Pool(12) as pool,gzip.open(out/"outcomes.csv.gz","wt",newline="") as f:
            w=csv.writer(f);w.writerow(["version","seed_index","outcome","route"])
            for v in versions:
                d={}
                for j,r in enumerate(pool.imap(task,(("B4",v,START+k) for k in range(N)),chunksize=1)):
                    o=r["outcome"]
                    if o not in ("win","loss","draw","limit"):raise RuntimeError(r.get("error"))
                    d[j]=o;w.writerow([v["label"],j,o,r.get("route","")])
                result["results"].append(dict(label=v["label"],outcomes=dict(Counter(d.values())),
                    paired=paired((d[j],data[j]) for j in range(N))))
                f.flush();save()
                print(v["label"],v["added"],v["removed"],flush=True)
        result["status"]="finished"
    except BaseException:
        result["status"]="interrupted";raise
    finally:save()

if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("--source",type=Path,required=True);p.add_argument("--out",type=Path,required=True)
    a=p.parse_args();main(a.source,a.out)
