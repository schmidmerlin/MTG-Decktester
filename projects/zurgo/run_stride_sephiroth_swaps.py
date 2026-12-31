"""Paired N300 single swaps against the independently recorded Gamble N500."""
import argparse
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
import csv
import gzip
import json
from pathlib import Path
import time
from . import run_gc_finalists as base
from .run_gamble_baseline_n500 import ROOT, BASE, SEED, VALID
from .review_adapter import submitted
from .sideboard_preflight import load_pool
from .run_b3_presence import is_land
from tools.pool_readiness import check_pool

IN=['Stridehangar Automaton','Sephiroth, Fabled SOLDIER // Sephiroth, One-Winged Angel']
REFERENCE=ROOT/'projects/zurgo/results/2026-12-31-b4-gamble-baseline-n500'
TARGET=300
TOTAL_CAP=7000


def plan():
    cfg=json.loads(BASE.read_text())
    deck=cfg['maindeck']
    data,_=submitted();data.update(load_pool()[3])
    assert not set(IN)&set(deck)
    with (REFERENCE/'cards.csv').open() as f:
        rows=[r for r in csv.DictReader(f) if r['card'] in deck and r['drawn_wr']
              and not is_land(r['card'],data)]
    rows.sort(key=lambda r:(float(r['drawn_wr']),-int(r['drawn_n']),r['card']))
    cuts=[r['card'] for r in rows[:10]]
    assert len(cuts)==10 and len(set(cuts))==10
    return cfg,cuts,rows[:10]


def init():
    base.BASE=BASE
    base.SEED=SEED
    base.init()


def play(job):
    name,cut,i=job
    row=base.attempt((name,i,cut))
    row.setdefault('cut',cut)
    return dict(candidate=name,**row)


def main():
    p=argparse.ArgumentParser()
    p.add_argument('--out',type=Path,required=True)
    p.add_argument('--workers',type=int,default=6)
    p.add_argument('--execute',action='store_true')
    a=p.parse_args()
    cfg,cuts,ranking=plan()
    pre=check_pool(ROOT,IN,['projects/zurgo/pilot_validation.json'])
    if not pre['ready']:raise SystemExit(str(pre))
    if not a.execute:
        print('Prepared:',len(IN)*len(cuts),'arms; N300 each. Explicit total budget approval required.');return
    if not a.out.exists():a.out.mkdir(parents=True)
    if any(a.out.iterdir()):raise SystemExit('Output must be empty')
    with gzip.open(REFERENCE/'games.jsonl.gz','rt') as f:
        raw=[json.loads(l) for l in f]
    ref={r['index']:r for r in raw if r['outcome'] in VALID}
    assert len(ref)==500
    indices=sorted(ref)
    assert all(ref[i]['seed']==SEED+i for i in indices)
    manifest=dict(bracket='B4',seed=SEED,target_valid=TARGET,total_attempt_cap=TOTAL_CAP,
        baseline_attempts=len(raw),reference=str(REFERENCE.relative_to(ROOT)),
        deck_sha256=cfg['deck_sha256'],incoming=IN,outgoing=cuts,
        selection=[dict(card=r['card'],drawn_n=int(r['drawn_n']),drawn_wr=float(r['drawn_wr'])) for r in ranking],
        sources=base.sources(),method='20 independent single swaps; shared matched baseline seeds and seats. No additional reference games.')
    (a.out/'plan.json').write_text(json.dumps(manifest,indent=2,ensure_ascii=False)+'\n')
    arms=[(n,c) for n in IN for c in cuts]
    done={arm:[] for arm in arms}
    tried=Counter()
    attempts=len(raw)
    start=time.monotonic()
    with ProcessPoolExecutor(max_workers=a.workers,initializer=init) as pool, gzip.open(a.out/'games.jsonl.gz','xt',encoding='utf8') as log:
        while attempts<TOTAL_CAP:
            jobs=[]
            for n,c in arms:
                need=TARGET-len(done[n,c])
                # Each new attempt consumes a distinct valid baseline seed for this arm.
                count=min(need,24,len(indices)-tried[n,c],TOTAL_CAP-attempts-len(jobs))
                if count>0:
                    jobs.extend((n,c,i) for i in indices[tried[n,c]:tried[n,c]+count])
                    tried[n,c]+=count
            if not jobs:break
            for r in pool.map(play,jobs,chunksize=8):
                log.write(json.dumps(r,ensure_ascii=False)+'\n')
                if r['outcome']=='error':
                    log.flush();raise RuntimeError(r.get('reason'))
                if r['outcome'] in VALID:done[r['candidate'],r['cut']].append(r['index'])
            attempts+=len(jobs);log.flush()
    result=dict(total_attempts=attempts,swap_attempts=attempts-len(raw),
        valid_pairs={n+' | '+c:len(v) for (n,c),v in done.items()},
        complete=all(len(v)==TARGET for v in done.values()),seconds=time.monotonic()-start)
    (a.out/'complete.json').write_text(json.dumps(result,indent=2)+'\n')
    print(result,flush=True)


if __name__=='__main__':main()
