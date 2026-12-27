"""B4 GC replacements, balanced over every incumbent GC slot.

Only cards explicitly marked pilot_ready may run. Other eligible cards remain
in the pool manifest for future implementation.
"""
import argparse, gzip, json, re, sys, random
from collections import Counter
from multiprocessing import Pool
from pathlib import Path

sys.path.insert(0,str(Path(__file__).resolve().parent))
import run_randomswap as engine
import common as metadata
from compact_randomswap import compact

ROOT=Path(__file__).resolve().parents[3]
pool=json.loads((ROOT/'projects/aragorn/gc_pool.json').read_text())
cards={c['name']:c for c in pool['cards']}
main_deck=set(engine.original_main)
incumbents=sorted(n for n in main_deck if n in cards and cards[n]['eligible'])
eligible=sorted(n for n,c in cards.items() if c['eligible'])
candidates=[n for n in eligible if n not in main_deck]
ready=list(candidates)  # The executable registry is checked before use.
for n in eligible:
    c=cards[n]
    metadata.cards[n]={k:v for k,v in c.items() if k not in ('eligible','exclusion','pilot_ready','permanent_fast_mana')}
    metadata.cards[n]['colors']=c['color_identity']
for n in eligible:
    engine.bridge.PIPS[n]=re.findall(r'\{([^}]+)\}',engine.bridge.cost(n))

def job(args):
    v,index=args
    return engine.task(('B4',v,index))

def main():
    p=argparse.ArgumentParser()
    p.add_argument('--out',type=Path,required=True)
    p.add_argument('--games-per-slot',type=int,default=120)
    p.add_argument('--workers',type=int,default=4)
    p.add_argument('--smoke',action='store_true')
    a=p.parse_args()
    if not 1<=a.games_per_slot<=300:p.error('1–300 games per slot')
    sys.path.insert(0,str(ROOT/'tools'))
    from pool_readiness import check_pool
    validation=check_pool(ROOT,candidates,["tools/card_rules_registry.json",
                                          "projects/aragorn/pilot_validation.json"])
    if not validation['ready']:
        p.exit(2, "Pool validation failed:\n"+json.dumps(validation,indent=2)+"\n")
    assert len(incumbents)<=6
    count=lambda deck:sum(n in cards and cards[n]['eligible'] for n in deck)
    fast=lambda deck:sum(n in cards and cards[n]['permanent_fast_mana'] for n in deck)
    assert fast(main_deck)<=3
    n=a.games_per_slot
    slots=list(incumbents)
    if len(slots)<6:
        non_gc=sorted(x for x in main_deck if x not in incumbents and not engine.common.landopt(x))
        slots.append(random.Random(20261227).choice(non_gc))
    variants=[]
    for new in ready:
        for slot,old in enumerate(slots):
            deck=main_deck-{old}|{new}
            assert len(deck)==99 and count(deck)<=6 and fast(deck)<=3
            variants.append(dict(id=len(variants),removed=[old],added=[new],slot=slot))
    if a.smoke:variants=[v for v in variants if v['slot']==0];n=min(n,3)
    a.out.mkdir(parents=True,exist_ok=False)
    (a.out/'selection.json').write_text(json.dumps(variants,indent=2))
    config=dict(bracket='B4',games_per_slot=n,incumbents=incumbents,eligible=eligible,
                slots=slots,ready=ready,pending=[x for x in candidates if x not in ready],
                seed_index_start=8000,max_gc=6,max_permanent_fast_mana=3,
                method='one-for-one replacement of each incumbent; matched seed schedule per slot')
    (a.out/'run.json').write_text(json.dumps(config,indent=2))
    baseline=[dict(id=-1,removed=[],added=[],slot=s) for s in range(len(slots))]
    jobs=((v,8000+v['slot']*n+j) for v in baseline+variants for j in range(n))
    counts=Counter()
    with gzip.open(a.out/'games.jsonl.gz','wt',encoding='utf8',compresslevel=6) as f,Pool(a.workers) as workers:
        for r in workers.imap(job,jobs,chunksize=1):
            counts[r['outcome']]+=1
            f.write(json.dumps(compact(r),ensure_ascii=False,separators=(',',':'))+'\n')
    print(dict(counts),flush=True)
    if counts['error']:raise SystemExit(1)

if __name__=='__main__':main()
