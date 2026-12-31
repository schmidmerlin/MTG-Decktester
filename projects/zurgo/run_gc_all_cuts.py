"""Bounded exhaustive B4 GC/cut screen, followed by fresh paired confirmations."""
import argparse
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
import csv
import gzip
import json
import math
from pathlib import Path
import time

from . import run_gc_finalists as base
from .report_gc_finalists import wilson
from tools.pool_readiness import check_pool

GCS = ["Jeska's Will", "Bolas's Citadel", "Orcish Bowmasters", "Gamble"]
SEED = 8650000000
SCREEN = 24
CONFIRM = 100
VALID = base.VALID


def init():
    base.SEED = SEED
    base.init()


def run(job):
    phase, name, cut, index = job
    row = base.attempt((name, index, cut))
    return dict(phase=phase, candidate=name, cut=cut, **{k:v for k,v in row.items() if k != 'cut'})


def jobs_for(cuts):
    yield from (('reference', 'reference', None, i) for i in range(SCREEN + CONFIRM))
    yield from (('screen', g, c, i) for g in GCS for c in cuts for i in range(SCREEN))


def write_json(path, obj):
    path.write_text(json.dumps(obj, indent=2, ensure_ascii=False)+'\n', encoding='utf8')


def paired(rows, ref):
    pairs = [(r, ref[r['index']]) for r in rows
             if r['outcome'] in VALID and ref[r['index']]['outcome'] in VALID]
    diffs = [int(r['outcome']=='win')-int(b['outcome']=='win') for r,b in pairs]
    n = len(diffs)
    d = sum(diffs)/n if n else None
    se = math.sqrt(sum((x-d)**2 for x in diffs)/(n-1)/n) if n > 1 else None
    return dict(paired_n=n, wins=sum(r['outcome']=='win' for r,b in pairs),
                reference_wins=sum(b['outcome']=='win' for r,b in pairs),
                delta_pp=100*d if n else None,
                low_pp=100*(d-1.96*se) if se is not None else None,
                high_pp=100*(d+1.96*se) if se is not None else None)


def metric(rows, card, key):
    valid = [r for r in rows if r['outcome'] in VALID and card in r.get(key, [])]
    n = len(valid)
    w = sum(r['outcome']=='win' for r in valid)
    lo, hi = wilson(w,n)
    return {key+'_n':n, key+'_wins':w, key+'_wr':100*w/n if n else None,
            key+'_low':lo, key+'_high':hi}


def pair_row(phase, g, c, rows, ref):
    out = dict(phase=phase, candidate=g, cut=c, attempts=len(rows),
               outcomes=json.dumps(dict(Counter(r['outcome'] for r in rows)), sort_keys=True))
    out.update(paired(rows,ref))
    for key in ('drawn','played','t4'):
        out.update({'in_'+k:v for k,v in metric(rows,g,key).items()})
        out.update({'out_'+k:v for k,v in metric(list(ref.values()),c,key).items()})
    return out


def order(row):
    # Paired effect first, then shrink the incoming drawn WR toward 25%.
    n = row['in_drawn_n']
    shrunk = (row['in_drawn_wins']+2.5)/(n+10)
    return (row['delta_pp'] is not None, row['delta_pp'] or 0, shrunk, row['cut'])


def csv_write(path, rows):
    with path.open('w', newline='', encoding='utf8') as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)


def main():
    p=argparse.ArgumentParser()
    p.add_argument('--out',type=Path,required=True)
    p.add_argument('--workers',type=int,default=6)
    p.add_argument('--execute',action='store_true')
    a=p.parse_args()
    deck, protected, cuts, _ = base.plan()
    pre=check_pool(base.ROOT,GCS,['projects/zurgo/pilot_validation.json'])
    if not pre['ready']:
        raise SystemExit(str(pre))
    total=len(GCS)*len(cuts)*SCREEN+len(GCS)*CONFIRM+SCREEN+CONFIRM
    assert total <= 5000 and len(cuts)==46
    manifest=dict(bracket='B4',seed=SEED,screen=SCREEN,confirm=CONFIRM,
        planned_attempts=total, candidates=GCS, protected=protected, eligible_cuts=cuts,
        reference_hash=base.sha(deck), sources=base.sources(),
        design='All individual nonland cuts; paired seeds and seats. Fresh confirmation for one screen leader per GC. All lands and protected cards retained.',
        ranking='Screen by paired deck win difference, tie by shrunk incoming drawn WR; exploratory and selection-biased.')
    a.out.mkdir(parents=True,exist_ok=True)
    if any(a.out.iterdir()):
        raise SystemExit('Output directory must be empty; no automatic reruns.')
    write_json(a.out/'plan.json',manifest)
    if not a.execute:
        print('Preflight passed; no games started.')
        return
    start=time.monotonic()
    allrows=[]
    with ProcessPoolExecutor(max_workers=a.workers,initializer=init) as pool:
        with gzip.open(a.out/'games.jsonl.gz','xt',encoding='utf8') as log:
            def consume(jobs):
                result=[]
                for row in pool.map(run,jobs,chunksize=8):
                    log.write(json.dumps(row,ensure_ascii=False)+'\n')
                    result.append(row)
                allrows.extend(result)
                return result
            first=consume(jobs_for(cuts))
            print('Screen and reference finished',len(first),flush=True)
            ref={r['index']:r for r in first if r['phase']=='reference'}
            grouped={}
            for r in first:
                if r['phase']=='screen':
                    grouped.setdefault((r['candidate'],r['cut']),[]).append(r)
            screen=[pair_row('screen',g,c,grouped[g,c],{i:ref[i] for i in range(SCREEN)})
                    for g in GCS for c in cuts]
            selected={g:max((r for r in screen if r['candidate']==g),key=order)['cut'] for g in GCS}
            write_json(a.out/'selection.json',selected)
            confirm=consume(('confirm',g,selected[g],i) for g in GCS for i in range(SCREEN,SCREEN+CONFIRM))
    ref2={i:ref[i] for i in range(SCREEN,SCREEN+CONFIRM)}
    confirmed=[pair_row('confirm',g,selected[g],[r for r in confirm if r['candidate']==g],ref2) for g in GCS]
    csv_write(a.out/'pairs.csv',screen+confirmed)
    csv_write(a.out/'confirmation.csv',confirmed)
    outcomes=dict(Counter(r['outcome'] for r in allrows))
    write_json(a.out/'summary.json',dict(attempts=len(allrows),outcomes=outcomes,
        seconds=time.monotonic()-start,selection=selected,confirmation=confirmed,
        technical_limits=outcomes.get('technical_limit',0)+outcomes.get('limit',0),bracket='B4',
        limitations='24 attempts per screened pair; only one cut per GC confirmed. Multiple comparisons and selection bias. Card WR is conditional. Limits excluded.'))
    print('Finished',len(allrows),outcomes,flush=True)


if __name__=='__main__':
    main()
