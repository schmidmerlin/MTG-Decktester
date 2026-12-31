"""Unpaired random single cuts against the current main, capped by total attempts."""
import argparse
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
import csv
import gzip
import json
from pathlib import Path
import random
import time
from . import run_gc_finalists as base
from .review_adapter import submitted
from .sideboard_preflight import load_pool, check_selected_pool
from .run_b3_presence import is_land
from tools.pool_readiness import check_pool

ROOT=Path(__file__).resolve().parents[2]
MAIN=ROOT/'projects/zurgo/current_main.json'
CANDIDATES=['Orcish Bowmasters','Gamble']
SEED=8910000000
TARGET=500
CAP=5000
VALID=base.VALID


def plan():
    cfg=json.loads(MAIN.read_text())
    deck=cfg['maindeck']
    data,_=submitted()
    data.update(load_pool()[3])
    assert base.sha(deck)==cfg['deck_sha256'] and len(deck)==99
    assert sum(is_land(c,data) for c in deck)==36
    assert not set(CANDIDATES)&set(deck)
    baseline=ROOT/'projects/zurgo/results/2026-12-31-b4-bolas-jeska-n1000/cards.csv'
    with baseline.open() as f:
        rows=[r for r in csv.DictReader(f) if r['card'] in deck and r['drawn_wr']]
    rows.sort(key=lambda r:(-float(r['drawn_wr']),-int(r['drawn_n']),r['card']))
    protected={r['card'] for r in rows[:20]}|{"Teferi's Protection"}
    cuts=sorted(c for c in set(deck) if not is_land(c,data) and c not in protected)
    assert cuts
    return cfg,sorted(protected),cuts


def init():
    base.BASE=MAIN
    base.SEED=SEED
    base.init()


def play(job):
    name,i,cut=job
    return dict(candidate=name,**base.attempt((name,i,cut)))


def main():
    p=argparse.ArgumentParser()
    p.add_argument('--out',type=Path,required=True)
    p.add_argument('--workers',type=int,default=6)
    p.add_argument('--execute',action='store_true')
    a=p.parse_args()
    cfg,protected,cuts=plan()
    pre=check_pool(ROOT,CANDIDATES+['Bolas\'s Citadel',"Jeska's Will"],['projects/zurgo/pilot_validation.json'])
    if not pre['ready'] or not check_selected_pool()['ready']:
        raise SystemExit('Pool preflight failed: '+str(pre))
    if not a.execute:
        print('Preflight passed. No games started.',len(cuts),'eligible cuts');return
    a.out.mkdir(parents=True,exist_ok=False)
    manifest=dict(bracket='B4',main=str(MAIN.relative_to(ROOT)),deck_sha256=cfg['deck_sha256'],
        candidates=CANDIDATES,target_drawn=TARGET,max_attempts=CAP,seed=SEED,
        protected=protected,eligible_cuts=cuts,sources=base.sources(),
        method='One random eligible nonland cut per game. No paired reference. Stop each candidate at 500 Drawn or at the shared cap.')
    (a.out/'plan.json').write_text(json.dumps(manifest,indent=2,ensure_ascii=False)+'\n')
    rng=random.Random(SEED)
    bags={n:[] for n in CANDIDATES}
    def next_cut(n):
        if not bags[n]:
            bags[n]=cuts.copy();rng.shuffle(bags[n])
        return bags[n].pop()
    seen=Counter();outcomes=Counter();attempts=0;start=time.monotonic()
    with ProcessPoolExecutor(max_workers=a.workers,initializer=init) as pool, gzip.open(a.out/'games.jsonl.gz','xt',encoding='utf8') as log:
        while attempts<CAP:
            active=[n for n in CANDIDATES if seen[n]<TARGET]
            if not active:break
            n=min(active,key=lambda x:(seen[x],x))
            size=min(24,TARGET-seen[n],CAP-attempts)
            jobs=[(n,attempts+j,next_cut(n)) for j in range(size)]
            for row in pool.map(play,jobs,chunksize=4):
                log.write(json.dumps(row,ensure_ascii=False)+'\n')
                outcomes[row['outcome']]+=1
                if row['outcome'] in VALID and n in row.get('drawn',[]):seen[n]+=1
                if row['outcome']=='error':
                    log.flush()
                    raise RuntimeError(row.get('reason'))
            attempts+=size
            log.flush()
            if attempts%240<24:print('Attempts',attempts,'Drawn',dict(seen),flush=True)
    result=dict(attempts=attempts,drawn=dict(seen),outcomes=dict(outcomes),
                seconds=time.monotonic()-start,target=TARGET,cap=CAP,
                target_met=all(seen[n]>=TARGET for n in CANDIDATES))
    (a.out/'complete.json').write_text(json.dumps(result,indent=2)+'\n')
    print(result,flush=True)


if __name__=='__main__':main()
