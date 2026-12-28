"""Replace the legacy-ID reference outcomes without rerunning valid swap variants."""
import argparse
import csv
import gzip
import hashlib
import json
import shutil
from collections import Counter
from multiprocessing import Pool
from pathlib import Path

from run_spellseeker_all_nonlands import task, START, GAMES, paired, plan
from simulation_fingerprint import digest

def main(p):
    m=json.loads((p/"run.json").read_text())
    ref,slots,variants=plan()
    if m["status"]!="finished" or m["reference_deck"]!=ref or m["variants"]!=variants:
        raise ValueError("Unexpected run")
    if "reference_repair" in m:raise ValueError("Already repaired")
    baseline=dict(id=-1,removed=[],added=[])
    with Pool(12) as workers:
        games=list(workers.imap(task,(("B4",baseline,START+j) for j in range(GAMES)),chunksize=1))
    if any(r["outcome"]=="error" for r in games):raise RuntimeError("Reference error")
    ref_out={j:r["outcome"] for j,r in enumerate(games)}
    if not all(x in ("win","loss","draw","limit") for x in ref_out.values()):raise ValueError("Unexpected result")
    outcomes={}
    with gzip.open(p/"outcomes.csv.gz","rt",newline="") as f:
        for r in csv.DictReader(f):
            i,j=int(r["variant"]),int(r["seed_index"])
            outcomes.setdefault(i,{})[j]=r
    if any(set(v)!=set(ref_out) for v in outcomes.values()):raise ValueError("Missing games")
    shutil.copy2(p/"outcomes.csv.gz",p/"outcomes_before_reference_fix.csv.gz")
    outcomes[-1]={j:dict(variant=-1,seed_index=j,outcome=x,route=games[j].get("route","")) for j,x in ref_out.items()}
    with gzip.open(p/"outcomes.tmp.gz","wt",newline="") as f:
        w=csv.DictWriter(f,fieldnames=["variant","seed_index","outcome","route"]);w.writeheader()
        for i in sorted(outcomes):
            for j in sorted(outcomes[i]):w.writerow(outcomes[i][j])
    (p/"outcomes.tmp.gz").replace(p/"outcomes.csv.gz")
    m["baseline"]=dict(Counter(ref_out.values()))
    for r in m["results"]:
        i=r["id"]
        r["paired"]=paired((outcomes[i][j]["outcome"],ref_out[j]) for j in ref_out)
    m["reference_repair"]=dict(reason="Legacy negative variant IDs bypassed reference translation",
        games=GAMES,seed_start=START,reference_deck_sha256=digest(ref),
        repair_source_sha256=hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
        executor_source_sha256=hashlib.sha256(Path(__file__).with_name("run_spellseeker_all_nonlands.py").read_bytes()).hexdigest(),
        original_run_sha256=m["run_sha256"])
    (p/"run.json").write_text(json.dumps(m,ensure_ascii=False,indent=2)+"\n")
    print("Repaired baseline",m["baseline"])

if __name__=="__main__":
    a=argparse.ArgumentParser();a.add_argument("run",type=Path);main(a.parse_args().run)
