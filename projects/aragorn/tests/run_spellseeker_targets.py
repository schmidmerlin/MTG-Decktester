"""Compare Spellseeker replacements with Bloom Tender retained."""
import argparse
import gzip
import json
from collections import Counter
from multiprocessing import Pool
from pathlib import Path

from run_sequential_swaps import ROOT, adapter, job, paired, compact
from pool_readiness import check_pool
from simulation_fingerprint import model_fingerprint, run_fingerprint

TARGETS = ["Welcoming Vampire", "Beast Whisperer", "Heronblade Elite",
           "Kutzil, Malamet Exemplar", "Kinnan, Bonder Prodigy", "Mass Appeal"]
START = 2026400000

def versions():
    main=set(adapter.base.engine.original_main)
    assert "Bloom Tender" in main and "Aura Shards" in main
    assert "Jeska's Will" not in main and "Spellseeker" not in main
    assert set(TARGETS)<=main
    base=dict(id=0,removed=["Aura Shards"],added=["Jeska's Will"],target=None)
    return [base]+[dict(id=i+1,removed=["Aura Shards",n],
                        added=["Jeska's Will","Spellseeker"],target=n)
                   for i,n in enumerate(TARGETS)]

def run(out,games,workers):
    plan=versions()
    validation=check_pool(ROOT,["Jeska's Will","Spellseeker"],
        ["tools/card_rules_registry.json","projects/aragorn/pilot_validation.json"])
    if not validation["ready"]:raise RuntimeError(json.dumps(validation))
    settings=dict(method="Spellseeker alternative targets",pilot="accepted-expanded",
                  seed_start=START,games=games)
    model=model_fingerprint(ROOT,"aragorn","projects/aragorn/aragorn_policy.py","B4",settings)
    out.mkdir(parents=True,exist_ok=False)
    m=dict(status="running",bracket="B4",versions=plan,model=model,validation=validation,
           games_per_version=games,seed_start=START,results=[],
           run_sha256=run_fingerprint(model["model_sha256"],plan,dict(start=START,count=games),settings))
    def save():(out/"run.json").write_text(json.dumps(m,ensure_ascii=False,indent=2)+"\n")
    save(); reference=None
    try:
        with Pool(workers) as pool,gzip.open(out/"games.jsonl.gz","wt",encoding="utf8",compresslevel=5) as f:
            for v in plan:
                outcomes={}
                for r in pool.imap(job,((v,START+j) for j in range(games)),chunksize=1):
                    if r["outcome"]=="error":raise RuntimeError(r.get("error"))
                    f.write(json.dumps(compact(r),ensure_ascii=False,separators=(",",":"))+"\n")
                    outcomes[r["seed"]]=r["outcome"]
                if len(outcomes)!=games:raise RuntimeError("Missing seeds")
                result=dict(id=v["id"],outcomes=dict(Counter(outcomes.values())))
                if reference is None:reference=outcomes
                else:result["vs_reference"]=paired((outcomes[s],reference[s]) for s in reference)
                m["results"].append(result);save()
                print("Completed",v["target"] or "reference",result,flush=True)
        m["status"]="finished"
    except BaseException:
        m["status"]="interrupted";raise
    finally:save()

if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("--out",type=Path,required=True)
    p.add_argument("--games",type=int,default=300)
    p.add_argument("--workers",type=int,default=8)
    a=p.parse_args()
    if not 1<=a.games<=300 or not 1<=a.workers<=16:p.error("invalid sample or worker count")
    run(a.out,a.games,a.workers)
