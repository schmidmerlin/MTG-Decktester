"""B4 single replacements, 300 valid games per incoming tutor."""
import argparse
from collections import Counter
from concurrent.futures import ProcessPoolExecutor, as_completed
import csv
import gzip
import json
from pathlib import Path
import random
import signal
import time
import traceback
from . import run_gc_explore as gc
from .tutor_review_rules import TutorPilot, TUTORS, INTENT, intent_data, BASELINE
from .run_land_shortlist import BASE
from .run_b4_individual_grid import sha, sources
from .run_b3_presence import is_land, summarize
from .land_metrics import include_fetches
from .sideboard_preflight import load_pool
from tools.pool_readiness import check_pool

ROOT = Path(__file__).resolve().parents[2]
SEED = 7900000000
VALID = {'win','loss','draw'}


def legacy_plan():
    cfg = json.loads(BASE.read_text())
    deck = cfg['maindeck']
    from .review_adapter import submitted
    data, _ = submitted()
    data.update(load_pool()[3]); data[INTENT] = intent_data()
    with BASELINE.open() as f:
        rows = [r for r in csv.DictReader(f) if r['origin']=='Main'
                and r['card'] in deck and not is_land(r['card'], data) and r['drawn_n']]
    rows.sort(key=lambda r: (-float(r['drawn_wr']), -int(r['drawn_n']), r['card']))
    protected = [r['card'] for r in rows[:20]]
    eligible = sorted(n for n in set(deck) if not is_land(n, data) and n not in protected)
    assert len(deck)==99 and cfg['lands']==36 and not set(TUTORS)&set(deck)
    assert len(protected)==20 and len(eligible)==43
    cuts = []
    rng = random.Random(SEED)
    while len(cuts)<320:
        block=eligible.copy(); rng.shuffle(block); cuts.extend(block)
    return deck, protected, eligible, cuts[:320], data


def plan():
    deck, _, _, _, data = legacy_plan()
    with BASELINE.open() as f:
        ranked = sorted((r for r in csv.DictReader(f) if r['origin']=='Main'
                         and r['card'] in deck and r['drawn_wr']),
                        key=lambda r: (-float(r['drawn_wr']), -int(r['drawn_n']), r['card']))
    protected = [r['card'] for r in ranked[:20]]
    eligible = sorted(n for n in set(deck) if not is_land(n,data) and n not in protected)
    assert len(protected)==20 and len(eligible)==47
    rng=random.Random(SEED); cuts=[]
    while len(cuts)<320:
        block=eligible.copy();rng.shuffle(block);cuts.extend(block)
    return deck,protected,eligible,cuts[:320],data


def init():
    from .run_b3_presence import DIRECT_TUTORS
    DIRECT_TUTORS.add(INTENT)
    gc.init()
    gc.engine.DATA[INTENT] = intent_data()
    signal.signal(signal.SIGALRM, gc.engine.alarm)


def attempt(job):
    name, i, cut = job
    try:
        signal.setitimer(signal.ITIMER_REAL,15)
        deck=[name if n==cut else n for n in json.loads(BASE.read_text())['maindeck']]
        engine=gc.engine
        cfg=engine.b4.High.default_config(); cfg.limit=30
        pod=[engine.b4.plan(SEED+i,j)['kind'] for j in range(3)]
        class Bounded(TutorPilot):
            def add(self,*a,**kw):
                if sum(len(p.board) for p in self.players)>=300:
                    raise TimeoutError('board limit')
                return super().add(*a,**kw)
        t=Bounded(['pilot',*pod],SEED+i,cfg); t.setup(); t.starting_seat=i%4
        t.prepare_sideboard(engine.DATA,[engine.COMMANDER,*deck])
        result=engine.run_table(t,'B4',i%4,cfg.limit,fixture='zurgo-tutor-review')
        events=result['events']
        decisions=Counter(e['card'].rsplit('#',1)[0] for e in events if e['event']=='search'
                          and e.get('source') in TUTORS)
        row=include_fetches(summarize(result),events,i%4)
        return dict(tutor=name,index=i,seed=SEED+i,seat=i%4,cut=cut,searches=dict(decisions),**row)
    except TimeoutError as exc:
        return dict(tutor=name,index=i,seed=SEED+i,cut=cut,outcome='technical_limit',reason=str(exc))
    except Exception:
        return dict(tutor=name,index=i,seed=SEED+i,cut=cut,outcome='error',reason=traceback.format_exc())
    finally:
        signal.setitimer(signal.ITIMER_REAL,0)


def main():
    p=argparse.ArgumentParser()
    p.add_argument('--out',type=Path,required=True)
    p.add_argument('--workers',type=int,default=6)
    p.add_argument('--execute',action='store_true')
    p.add_argument('--reuse',type=Path)
    a=p.parse_args()
    deck,protected,eligible,cuts,data=plan()
    pre=check_pool(ROOT,TUTORS,['projects/zurgo/pilot_validation.json'])
    if not pre['ready']: raise SystemExit(str(pre))
    manifest=dict(bracket='B4',baseline_sha256=sha(deck),baseline_source=str(BASELINE.relative_to(ROOT)),
        tutors=TUTORS,protected_top20=protected,eligible_out=eligible,cuts=cuts,seed=SEED,
        games_per_tutor=300,maximum_attempts=1600,seconds_per_game=15,turn_limit=30,
        sources=sources(),method='One tutor in, one balanced random nonland out. Same seed, seat and cut schedule for each tutor; first 300 valid games per tutor. No new baseline.')
    if not a.execute:
        print(json.dumps({k:manifest[k] for k in ('tutors','protected_top20','maximum_attempts')},indent=2)); return
    a.out.mkdir(parents=True,exist_ok=False)
    (a.out/'manifest.json').write_text(json.dumps(manifest,indent=2,ensure_ascii=False)+'\n')
    reused=[]
    if a.reuse:
        with gzip.open(a.reuse,'rt') as f: reused=[json.loads(x) for x in f]
        assert all(r['tutor'] in ('Demonic Tutor','Diabolic Intent') for r in reused)
        assert all(sum(r['tutor']==n and r['outcome'] in VALID for r in reused)==300 for n in ('Demonic Tutor','Diabolic Intent'))
    start=time.monotonic(); attempts=0
    with ProcessPoolExecutor(max_workers=a.workers,initializer=init) as pool, gzip.open(a.out/'games.jsonl.gz','xt') as f:
        # Fixed blocks prevent scheduling beyond the per-card target plus retry reserve.
        for row in reused:
            f.write(json.dumps(row,ensure_ascii=False)+'\n')
        for name in TUTORS:
            if any(r['tutor']==name for r in reused): continue
            valid=0
            for offset in range(0,320,8):
                if valid>=300: break
                size=min(8,300-valid,320-offset)
                for row in pool.map(attempt,[(name,i,cuts[i]) for i in range(offset,offset+size)]):
                    f.write(json.dumps(row,ensure_ascii=False)+'\n'); attempts+=1
                    if row['outcome']=='error':
                        f.flush(); raise RuntimeError(row['reason'])
                    valid+=row['outcome'] in VALID
                f.flush()
            if valid!=300: raise RuntimeError(f'{name}: only {valid} valid games')
            print(name,valid,'total attempts',attempts,flush=True)
    (a.out/'complete.json').write_text(json.dumps(dict(attempts=attempts,valid=1500,reused_attempts=len(reused),
        seconds=time.monotonic()-start),indent=2)+'\n')


if __name__=='__main__': main()
