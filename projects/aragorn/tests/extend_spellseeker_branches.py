"""Extend the unchanged Spellseeker branch cohort from 300 to 500 games."""
import argparse
import csv
import gzip
import hashlib
import json
from collections import Counter
from multiprocessing import Pool
from pathlib import Path

from run_spellseeker_branches import ROOT, task, paired, plan, START
from simulation_fingerprint import digest

def main(source,out):
    m=json.loads((source/"run.json").read_text())
    if m["status"]!="finished" or m["settings"]["games"]!=300 or m["settings"]["seed_start"]!=START:
        raise ValueError("Unexpected source cohort")
    for name,sha in m["model"]["sources"].items():
        if hashlib.sha256((ROOT/name).read_bytes()).hexdigest()!=sha:
            raise ValueError("Model source changed: "+name)
    ref,variants=plan()
    if ref!=m["reference_deck"] or variants!=m["versions"]:raise ValueError("Decks changed")
    outcomes={v["label"]:{} for v in variants}
    with gzip.open(source/"outcomes.csv.gz","rt",newline="") as f:
        for r in csv.DictReader(f):
            label,j=r["version"],int(r["seed_index"])
            if j in outcomes[label]:raise ValueError("Duplicate game")
            outcomes[label][j]=r["outcome"]
    if any(set(v)!=set(range(300)) for v in outcomes.values()):raise ValueError("Missing original games")
    out.mkdir(parents=True,exist_ok=False)
    with Pool(12) as workers:
        for v in variants:
            jobs=(("B4",v,START+i) for i in range(300,500))
            for j,r in enumerate(workers.imap(task,jobs,chunksize=1),start=300):
                if r["outcome"] not in ("win","loss","draw","limit"):raise RuntimeError(r.get("error"))
                outcomes[v["label"]][j]=r["outcome"]
    with gzip.open(out/"outcomes.csv.gz","wt",newline="") as f:
        w=csv.writer(f);w.writerow(["version","seed_index","outcome"])
        for label,values in outcomes.items():
            for j,o in sorted(values.items()):w.writerow([label,j,o])
    results=[]
    for v in variants:
        label=v["label"];c=dict(label=label,outcomes=dict(Counter(outcomes[label].values())))
        if label!="Reference":
            target="Reference" if label=="V1" else "V1"
            c.update(comparison=target,paired=paired((outcomes[label][j],outcomes[target][j]) for j in range(500)))
        results.append(c)
    m.update(settings=dict(m["settings"],games=500),results=results,
             extension=dict(source_run_sha256=m["run_sha256"],original_games=300,
                            additional_games=200,source_sha256=hashlib.sha256(Path(__file__).read_bytes()).hexdigest()))
    m["run_sha256"]=digest(dict(original=m["extension"]["source_run_sha256"],
                               settings=m["settings"],extension=m["extension"]))
    (out/"run.json").write_text(json.dumps(m,ensure_ascii=False,indent=2)+"\n")
    print("Extended all",len(variants),"versions to 500")
if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("source",type=Path);p.add_argument("out",type=Path);a=p.parse_args()
    main(a.source,a.out)
