"""Test each removed card back into the proposed final list on matched seeds."""
import argparse
import csv
import gzip
import hashlib
import json
from collections import Counter
from multiprocessing import Pool
from pathlib import Path

from confirm_spellseeker_chord_arwen import ROOT, N, START, plan, task, paired
from simulation_fingerprint import digest

def main(source,out):
    prior=json.loads((source/"run.json").read_text())
    if prior["status"]!="finished" or prior["settings"]["games"]!=N or prior["settings"]["seed_start"]!=START:
        raise ValueError("Incompatible confirmation")
    for name,sha in prior["model"]["sources"].items():
        if hashlib.sha256((ROOT/name).read_bytes()).hexdigest()!=sha:raise ValueError("Pilot changed: "+name)
    ref,versions=plan()
    if ref!=prior["reference_deck"]:raise ValueError("Reference changed")
    by={v["label"]:v for v in versions}
    selected=[by["V3a"],by["V2a"]]
    assert selected[0]["added"]==["Aragorn and Arwen, Wed"]
    assert selected[1]["added"]==["Chord of Calling"]
    data={v["label"]:{} for v in prior["versions"]}
    with gzip.open(source/"outcomes.csv.gz","rt",newline="") as f:
        for r in csv.DictReader(f):data[r["version"]][int(r["seed_index"])]=r["outcome"]
    if any(set(d)!=set(range(N)) for d in data.values()):raise ValueError("Missing source games")
    out.mkdir(parents=True,exist_ok=False)
    with Pool(12) as pool,gzip.open(out/"outcomes.csv.gz","wt",newline="") as f:
        w=csv.writer(f);w.writerow(["version","seed_index","outcome","route"])
        for v in selected:
            d={}
            for j,r in enumerate(pool.imap(task,(("B4",v,START+k) for k in range(N)),chunksize=1)):
                if r["outcome"] not in ("win","loss","draw","limit"):raise RuntimeError(r.get("error"))
                d[j]=r["outcome"];w.writerow([v["label"],j,r["outcome"],r.get("route","")])
            data[v["label"]]=d
    results=[]
    for label in ("V0","V2a+V3a","V3a","V2a"):
        r=dict(label=label,outcomes=dict(Counter(data[label].values())))
        if label!="V0+none":
            target="V0" if label=="V2a+V3a" else "V2a+V3a" if label in ("V3a","V2a") else None
            if target:r.update(comparison=target,paired=paired((data[label][j],data[target][j]) for j in range(N)))
        results.append(r)
    m=dict(status="finished",games=N,seed_start=START,source_run_sha256=prior["run_sha256"],
           model_sha256=prior["model"]["model_sha256"],versions=selected,results=results,
           method="Fresh confirmation plus two single reversions; comparisons paired on the same seeds.")
    m["run_sha256"]=digest(m)
    (out/"run.json").write_text(json.dumps(m,ensure_ascii=False,indent=2)+"\n")
    print(json.dumps(results,indent=2))
if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("--source",type=Path,required=True);p.add_argument("--out",type=Path,required=True)
    a=p.parse_args();main(a.source,a.out)
