"""Continue the strongest exploratory Spellseeker branch, paired to its saved games."""
import argparse
import gzip
import json
from collections import Counter
from pathlib import Path
from multiprocessing import Pool

from run_spellseeker_targets import ROOT, START, adapter, job, paired, compact, check_pool, model_fingerprint, run_fingerprint

SOURCE=ROOT/"projects/aragorn/results/2026-12-28-b4-spellseeker-targets-01"
PAIRS=[("Aura Shards","Jeska's Will"),("Heronblade Elite","Spellseeker"),
       ("Mass Appeal","Éowyn, Shieldmaiden"),("Welcoming Vampire","Finale of Devastation"),
       ("Kinnan, Bonder Prodigy","Imperial Recruiter")]

def run(out,workers):
    source=json.loads((SOURCE/"run.json").read_text())
    if source["status"]!="finished" or source["games_per_version"]!=300:raise ValueError("Invalid source")
    out.mkdir(parents=True,exist_ok=False)
    plan=[];removed=[];added=[]
    for i,(old,new) in enumerate(PAIRS):
        removed.append(old);added.append(new)
        if i>=1:plan.append(dict(id=i-1,removed=removed.copy(),added=added.copy(),
                                  step=None if i==1 else dict(out=old,in_=new)))
    validation=check_pool(ROOT,[n for _,n in PAIRS],
                         ["tools/card_rules_registry.json","projects/aragorn/pilot_validation.json"])
    if not validation["ready"]:raise RuntimeError(json.dumps(validation))
    settings=dict(method="Spellseeker Heronblade branch continuation",seed_start=START,games=300,pilot="accepted-expanded")
    model=model_fingerprint(ROOT,"aragorn","projects/aragorn/aragorn_policy.py","B4",settings)
    if model["model_sha256"]!=source["model"]["model_sha256"]:
        # The added runner is part of the conservative fingerprint. Verify original
        # source files have not changed before reusing the reference.
        for name,sha in source["model"]["sources"].items():
            if model["sources"].get(name)!=sha:raise ValueError("Source changed: "+name)
    m=dict(status="running",bracket="B4",games_per_version=300,seed_start=START,versions=plan,
           source=str(SOURCE.relative_to(ROOT)),source_version=3,model=model,validation=validation,
           run_sha256=run_fingerprint(model["model_sha256"],plan,dict(start=START,count=300),settings),results=[])
    def save():(out/"run.json").write_text(json.dumps(m,ensure_ascii=False,indent=2)+"\n")
    save()
    reference={}
    try:
        with gzip.open(out/"games.jsonl.gz","wt",encoding="utf8",compresslevel=5) as f,Pool(workers) as pool:
            for line in gzip.open(SOURCE/"games.jsonl.gz","rt"):
                r=json.loads(line)
                if r["variant"]!=3:continue
                r["variant"]=0;reference[r["seed"]]=r["outcome"]
                f.write(json.dumps(r,ensure_ascii=False,separators=(",",":"))+"\n")
            if len(reference)!=300:raise ValueError("Missing reference")
            m["results"].append(dict(id=0,outcomes=dict(Counter(reference.values()))));save()
            for v in plan[1:]:
                current={}
                for r in pool.imap(job,((v,START+j) for j in range(300)),chunksize=1):
                    if r["outcome"]=="error":raise RuntimeError(r.get("error"))
                    f.write(json.dumps(compact(r),ensure_ascii=False,separators=(",",":"))+"\n")
                    current[r["seed"]]=r["outcome"]
                if current.keys()!=reference.keys():raise ValueError("Missing seeds")
                entry=dict(id=v["id"],outcomes=dict(Counter(current.values())),
                           adjacent=paired((current[s],reference[s]) for s in reference))
                m["results"].append(entry);save()
                print("Completed",entry,flush=True);reference=current
        m["status"]="finished"
    except BaseException:
        m["status"]="interrupted";raise
    finally:save()

if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("--out",type=Path,required=True);p.add_argument("--workers",type=int,default=8)
    a=p.parse_args()
    if not 1<=a.workers<=16:p.error("invalid worker count")
    run(a.out,a.workers)
