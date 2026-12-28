"""Paired individual swaps on the verified Spellseeker reference."""
import argparse
import gzip
import json
import random
from collections import Counter
from multiprocessing import Pool
from pathlib import Path

from run_spellseeker_verified import ROOT, adapter, inputs, task as translated_task, check_pool
from run_gc_all_slots import paired
from simulation_fingerprint import model_fingerprint, run_fingerprint

CANDIDATES = ["Aragorn and Arwen, Wed", "Nature's Will", "Starting Town",
              "Eldritch Evolution", "Chord of Calling", "Elvish Spirit Guide"]
START = 2041000000
GAMES = 300

def plan():
    _, ref, _ = inputs()
    land = adapter.base.is_land
    slots = sorted(n for n in ref if not land(n))
    assert len(slots)==63 and not set(CANDIDATES)&ref
    rng=random.Random(20261234)
    variants=[dict(id=-1,removed=[],added=[],incoming=None,outgoing=None,lands=36)]
    for incoming in CANDIDATES:
        order=slots[:];rng.shuffle(order)
        for outgoing in order:
            deck=(ref-{outgoing})|{incoming}
            assert len(deck)==99
            variants.append(dict(id=len(variants)-1,removed=[outgoing],added=[incoming],
                incoming=incoming,outgoing=outgoing,lands=sum(bool(land(n)) for n in deck)))
    assert len({(v["incoming"],v["outgoing"]) for v in variants[1:]})==378
    return sorted(ref), slots, variants

def task(job):
    bracket, variant, seed = job
    # The legacy executor treats negative IDs as "use original deck".
    # Translate the reference with a nonnegative ID as well.
    if variant["id"] == -1:
        variant = dict(variant, id=0)
    return translated_task((bracket, variant, seed))


def main():
    p=argparse.ArgumentParser()
    p.add_argument("--out",type=Path,required=True)
    p.add_argument("--workers",type=int,default=12)
    a=p.parse_args()
    if not 1<=a.workers<=16:p.error("workers must be 1–16")
    ref,slots,variants=plan()
    validation=check_pool(ROOT,[*CANDIDATES,"Jeska's Will","Spellseeker"],
                          ["tools/card_rules_registry.json","projects/aragorn/pilot_validation.json"])
    if not validation["ready"]:raise RuntimeError(json.dumps(validation))
    settings=dict(method="paired individual swaps vs Spellseeker reference",games=GAMES,
                  seed_start=START,order_seed=20261234,land_policy="all nonland slots; Starting Town adds one land")
    model=model_fingerprint(ROOT,"aragorn","projects/aragorn/aragorn_policy.py","B4",settings)
    manifest=dict(status="running",settings=settings,model=model,validation=validation,
        reference_deck=ref,candidates=CANDIDATES,nonland_slots=slots,variants=variants,results=[],
        run_sha256=run_fingerprint(model["model_sha256"],variants,dict(start=START,count=GAMES),settings))
    a.out.mkdir(parents=True,exist_ok=False)
    def save():
        tmp=a.out/"run.tmp";tmp.write_text(json.dumps(manifest,ensure_ascii=False,indent=2)+"\n")
        tmp.replace(a.out/"run.json")
    save()
    ref_out={}
    try:
        with Pool(a.workers) as workers, gzip.open(a.out/"outcomes.csv.gz","wt",encoding="utf8",compresslevel=6) as log:
            log.write("variant,seed_index,outcome,route\n")
            for v in variants:
                result={}
                jobs=(("B4",v,START+j) for j in range(GAMES))
                for j,r in enumerate(workers.imap(task,jobs,chunksize=1)):
                    o=r["outcome"]
                    if o=="error":raise RuntimeError(r.get("error"))
                    result[j]=o
                    log.write(f'{v["id"]},{j},{o},{r.get("route","")}\n')
                if len(result)!=GAMES:raise RuntimeError("Missing games")
                if v["id"]==-1:ref_out=result
                else:
                    manifest["results"].append(dict(id=v["id"],outcomes=dict(Counter(result.values())),
                        paired=paired((result[j],ref_out[j]) for j in range(GAMES))))
                if v["id"]==-1:manifest["baseline"]=dict(Counter(result.values()))
                log.flush();save()
                print("Completed",v["id"],v["incoming"],v["outgoing"],flush=True)
        manifest["status"]="finished"
    except BaseException:
        manifest["status"]="interrupted";raise
    finally:save()

if __name__=="__main__":main()
