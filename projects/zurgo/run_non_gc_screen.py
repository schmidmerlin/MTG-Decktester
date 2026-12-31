"""Budgeted unpaired single swaps against the accepted Zurgo main."""
import argparse
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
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
POOL=ROOT/'projects/zurgo/non_gc_swap_pool.json'
EXTRA=ROOT/'projects/zurgo/non_gc_oracle.json'
SEED=8990000000
CAP=5000
VALID=base.VALID


def plan():
    cfg=json.loads(MAIN.read_text())
    candidates=json.loads(POOL.read_text())['candidates']
    deck=cfg['maindeck']
    data,_=submitted()
    data.update(load_pool()[3])
    data.update(json.loads(EXTRA.read_text()))
    assert len(deck)==99 and base.sha(deck)==cfg['deck_sha256']
    assert sum(is_land(c,data) for c in deck)==36
    assert len(candidates)==len(set(candidates)) and not set(candidates)&set(deck)
    assert all(c in data and not is_land(c,data) for c in candidates)
    gc={c['name'] for c in json.loads((ROOT/'projects/aragorn/gc_pool.json').read_text())['cards']}
    assert not set(candidates)&gc
    import csv
    with (ROOT/'projects/zurgo/results/2026-12-31-b4-bolas-jeska-n1000/cards.csv').open() as f:
        rows=[r for r in csv.DictReader(f) if r['card'] in deck and r['drawn_wr']]
    rows.sort(key=lambda r:(-float(r['drawn_wr']),-int(r['drawn_n']),r['card']))
    protected={r['card'] for r in rows[:20]}|{"Teferi's Protection",'Gamble'}
    cuts=sorted(c for c in set(deck) if not is_land(c,data) and c not in protected)
    return cfg,candidates,sorted(protected),cuts


def init():
    base.BASE=MAIN
    base.SEED=SEED
    base.init()
    base.gc.engine.DATA.update(json.loads(EXTRA.read_text()))


def play(job):
    name,i,cut=job
    return dict(candidate=name,**base.attempt((name,i,cut)))


def main():
    p=argparse.ArgumentParser()
    p.add_argument('--out',type=Path,required=True)
    p.add_argument('--workers',type=int,default=6)
    p.add_argument('--execute',action='store_true')
    a=p.parse_args()
    cfg,names,protected,cuts=plan()
    pre=check_pool(ROOT,names+['Gamble'],['projects/zurgo/pilot_validation.json'])
    if not pre['ready'] or not check_selected_pool()['ready']:
        raise SystemExit(str(pre))
    if not a.execute:
        print('Preflight passed',len(names),'candidates',len(cuts),'cuts');return
    a.out.mkdir(parents=True,exist_ok=False)
    rng=random.Random(SEED)
    counts={n:CAP//len(names)+(i<CAP%len(names)) for i,n in enumerate(names)}
    assignments=[]
    for n in names:
        bag=[]
        for _ in range(counts[n]):
            if not bag:
                bag=cuts.copy();rng.shuffle(bag)
            assignments.append((n,bag.pop()))
    rng.shuffle(assignments)
    jobs=[(n,i,c) for i,(n,c) in enumerate(assignments)]
    manifest=dict(bracket='B4',seed=SEED,attempt_cap=CAP,attempts_per_candidate=counts,
        main=str(MAIN.relative_to(ROOT)),deck_sha256=cfg['deck_sha256'],candidates=names,
        protected=protected,eligible_cuts=cuts,sources=base.sources(),
        method='One nonland random cut per game, balanced shuffled cut bags. Unpaired seeds. No extra reference games.')
    (a.out/'plan.json').write_text(json.dumps(manifest,indent=2,ensure_ascii=False)+'\n')
    (a.out/'main.json').write_text(MAIN.read_text())
    outcomes=Counter();start=time.monotonic()
    with ProcessPoolExecutor(max_workers=a.workers,initializer=init) as pool, gzip.open(a.out/'games.jsonl.gz','xt',encoding='utf8') as log:
        for row in pool.map(play,jobs,chunksize=8):
            log.write(json.dumps(row,ensure_ascii=False)+'\n')
            outcomes[row['outcome']]+=1
            if row['outcome']=='error':
                log.flush();raise RuntimeError(row.get('reason'))
    result=dict(attempts=sum(outcomes.values()),outcomes=dict(outcomes),seconds=time.monotonic()-start)
    (a.out/'complete.json').write_text(json.dumps(result,indent=2)+'\n')
    print(result,flush=True)


if __name__=='__main__':
    main()
