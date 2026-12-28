"""Test Imperial Recruiter for Kinnan on the leading Spellseeker branch."""
import argparse
import gzip
import json
from collections import Counter
from multiprocessing import Pool
from pathlib import Path

from run_spellseeker_targets import ROOT, adapter, job, paired, compact, check_pool, model_fingerprint, run_fingerprint

START=2026500000

def versions():
    main=set(adapter.base.engine.original_main)
    removed=["Aura Shards","Heronblade Elite"]
    added=["Jeska's Will","Spellseeker"]
    assert set(removed+["Kinnan, Bonder Prodigy","Bloom Tender"])<=main
    assert not set(added+["Imperial Recruiter"])&main
    return [dict(id=0,removed=removed,added=added,target=None),
            dict(id=1,removed=removed+["Kinnan, Bonder Prodigy"],
                 added=added+["Imperial Recruiter"],target="Kinnan, Bonder Prodigy")]

def run(out,workers):
    plan=versions()
    validation=check_pool(ROOT,["Jeska's Will","Spellseeker","Imperial Recruiter"],
        ["tools/card_rules_registry.json","projects/aragorn/pilot_validation.json"])
    if not validation["ready"]:raise RuntimeError(json.dumps(validation))
    settings=dict(method="Kinnan to Imperial on Spellseeker branch",seed_start=START,games=300,pilot="accepted-expanded")
    model=model_fingerprint(ROOT,"aragorn","projects/aragorn/aragorn_policy.py","B4",settings)
    out.mkdir(parents=True,exist_ok=False)
    m=dict(status="running",bracket="B4",versions=plan,model=model,validation=validation,
           games_per_version=300,seed_start=START,results=[],
           run_sha256=run_fingerprint(model["model_sha256"],plan,dict(start=START,count=300),settings))
    def save():(out/"run.json").write_text(json.dumps(m,ensure_ascii=False,indent=2)+"\n")
    save();reference=None
    try:
        with Pool(workers) as pool,gzip.open(out/"games.jsonl.gz","wt",encoding="utf8",compresslevel=5) as f:
            for v in plan:
                current={}
                for r in pool.imap(job,((v,START+j) for j in range(300)),chunksize=1):
                    if r["outcome"]=="error":raise RuntimeError(r.get("error"))
                    f.write(json.dumps(compact(r),ensure_ascii=False,separators=(",",":"))+"\n")
                    current[r["seed"]]=r["outcome"]
                if len(current)!=300:raise ValueError("Missing seeds")
                entry=dict(id=v["id"],outcomes=dict(Counter(current.values())))
                if reference is not None:
                    if current.keys()!=reference.keys():raise ValueError("Unmatched seeds")
                    entry["adjacent"]=paired((current[s],reference[s]) for s in reference)
                m["results"].append(entry);save()
                print(entry,flush=True);reference=current
        m["status"]="finished"
    except BaseException:
        m["status"]="interrupted";raise
    finally:save()

if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("--out",type=Path,required=True);p.add_argument("--workers",type=int,default=8)
    a=p.parse_args()
    if not 1<=a.workers<=16:p.error("invalid worker count")
    run(a.out,a.workers)
