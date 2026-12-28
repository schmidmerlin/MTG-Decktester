"""Random multi-swaps around the Spellseeker branch, paired with +1 land."""
import argparse
import gzip
import json
import math
import random
from collections import Counter
from multiprocessing import Pool
from pathlib import Path

from run_spellseeker_targets import ROOT, adapter, job, compact, check_pool, model_fingerprint, run_fingerprint
import saved_pool_rules

START=2026600000
COUNT=16
GAMES=300
K=4
VALID={"win","loss","draw"}

def setup():
    saved_pool_rules.install()

def plan():
    setup()
    base=(set(adapter.base.engine.original_main)-{"Aura Shards","Heronblade Elite"})|{"Jeska's Will","Spellseeker"}
    data=json.loads((ROOT/"projects/aragorn/sequential_deferred_pool.json").read_text())
    candidates=set(data["deferred"]+data["other_unselected"]+data["removed_in_sequence"]+
                   ["Heronblade Elite"]+data["land_options_proposed"])-base
    land=adapter.base.is_land
    ml=sorted(n for n in base if land(n));mn=sorted(base-set(ml))
    pl=sorted(n for n in candidates if land(n));pn=sorted(candidates-set(pl))
    assert len(base)==99 and len(ml)==36 and len(pl)>=1
    original=set(adapter.base.engine.original_main)
    def variant(ident,deck,mode,block):
        assert len(deck)==99
        return dict(id=ident,removed=sorted(original-deck),added=sorted(deck-original),
                    mode=mode,block=block,lands=sum(map(land,deck)))
    result=[variant(0,base,"reference",-1)]
    rng=random.Random(20261231)
    for block in range(COUNT):
        # Uniform subset pairs conditional on keeping land count fixed.
        choices=[(q,math.comb(len(ml),q)*math.comb(len(mn),K-q)*
                    math.comb(len(pl),q)*math.comb(len(pn),K-q))
                 for q in range(K+1) if q<=len(ml) and q<=len(pl)
                 and K-q<=len(mn) and K-q<=len(pn)]
        ticket=rng.randrange(sum(w for _,w in choices))
        for q,w in choices:
            if ticket<w:break
            ticket-=w
        out=set(rng.sample(ml,q)+rng.sample(mn,K-q))
        inc=set(rng.sample(pl,q)+rng.sample(pn,K-q))
        neutral=(base-out)|inc
        extra_land=rng.choice(sorted(set(pl)-inc))
        extra_out=rng.choice(sorted(set(mn)-out))
        plus=(neutral-{extra_out})|{extra_land}
        result.append(variant(1+2*block,neutral,"neutral",block))
        result.append(variant(2+2*block,plus,"plus_land",block))
    return result, sorted(candidates), sorted(base)

def run(out,workers):
    variants,candidates,base=plan()
    validation=check_pool(ROOT,[*candidates,"Jeska's Will","Spellseeker"],
        ["tools/card_rules_registry.json","projects/aragorn/pilot_validation.json"])
    if not validation["ready"]:raise RuntimeError(json.dumps(validation))
    settings=dict(method="uniform land-neutral four swaps plus paired extra land",
                  variants=COUNT,games=GAMES,seed_start=START,selection_seed=20261231,
                  pilot="accepted-expanded with saved pool rules")
    model=model_fingerprint(ROOT,"aragorn","projects/aragorn/aragorn_policy.py","B4",settings)
    out.mkdir(parents=True,exist_ok=False)
    m=dict(status="running",bracket="B4",model=model,settings=settings,versions=variants,
           candidates=candidates,reference_deck=base,validation=validation,results=[],
           run_sha256=run_fingerprint(model["model_sha256"],variants,dict(start=START,count=GAMES),settings))
    def save():(out/"run.json").write_text(json.dumps(m,ensure_ascii=False,indent=2)+"\n")
    save()
    try:
        with Pool(workers) as pool,gzip.open(out/"games.jsonl.gz","wt",encoding="utf8",compresslevel=5) as f:
            for v in variants:
                outcomes={}
                for r in pool.imap(job,((v,START+j) for j in range(GAMES)),chunksize=1):
                    if r["outcome"]=="error":raise RuntimeError(r.get("error"))
                    f.write(json.dumps(compact(r),ensure_ascii=False,separators=(",",":"))+"\n")
                    outcomes[r["seed"]]=r["outcome"]
                if len(outcomes)!=GAMES:raise ValueError("Missing seeds")
                m["results"].append(dict(id=v["id"],outcomes=dict(Counter(outcomes.values()))))
                save();print("Completed",v["id"],v["mode"],m["results"][-1]["outcomes"],flush=True)
        m["status"]="finished"
    except BaseException:
        m["status"]="interrupted";raise
    finally:save()

if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("--out",type=Path,required=True);p.add_argument("--workers",type=int,default=8)
    a=p.parse_args()
    if not 1<=a.workers<=16:p.error("invalid worker count")
    run(a.out,a.workers)
