"""Independent B4 baseline followed by balanced three-card random swaps."""
import argparse
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
import gzip
import json
from pathlib import Path
import random
import signal
import traceback

from . import run_gc_explore as gc
from .run_land_shortlist import BASE
from .run_b4_individual_grid import sha, sources
from .run_b3_presence import is_land, summarize
from .review_adapter import submitted
from .sideboard_preflight import load_pool, check_selected_pool
from tools.pool_readiness import check_pool

ROOT=Path(__file__).resolve().parents[2]
IN=["Jeska's Will",'Orcish Bowmasters','Vampiric Tutor','Simian Spirit Guide',
    'Iroas, God of Victory','Ophiomancer','Bartolomé del Presidio']
BASE_SEED=7600000000
SWAP_SEED=7700000000
DESIGN_SEED=20261231
VALID={'win','loss','draw'}
CAP=1200


def build():
    cfg=json.loads(BASE.read_text())
    deck=cfg['maindeck']
    data,_=submitted();data.update(load_pool()[3])
    assert len(deck)==99 and cfg['lands']==36 and sha(deck)==cfg['deck_sha256']
    out=sorted({n for n in deck if not is_land(n,data)})
    assert len(out)==63 and not set(IN)&set(deck)
    rng=random.Random(DESIGN_SEED);rng.shuffle(out)
    arms=[]
    gcards={c['name']:c for c in json.loads((ROOT/'projects/aragorn/gc_pool.json').read_text())['cards']}
    for block in range(3):
        order=IN.copy();rng.shuffle(order)
        for j in range(7):
            inc=[order[(j+k)%7] for k in range(3)]
            index=len(arms);cut=out[3*index:3*index+3]
            replacement=dict(zip(cut,inc))
            changed=[replacement.get(n,n) for n in deck]
            assert len(changed)==99 and sum(is_land(n,data) for n in changed)==36
            assert sum(n in gcards for n in changed+['Zurgo Stormrender'])<=6
            assert sum(n in gcards and gcards[n]['permanent_fast_mana'] for n in changed)<=3
            arms.append(dict(id=f'v{index:02}',incoming=inc,outgoing=cut,deck=changed,
                             games=34 if block==0 else 33,sha256=sha(changed)))
    assert all(sum(a['games'] for a in arms if n in a['incoming'])==300 for n in IN)
    assert sum(a['games'] for a in arms)==700
    return deck,arms


def init():
    gc.init()


def attempt(job):
    phase,index,deck=job
    seed=(BASE_SEED if phase=='baseline' else SWAP_SEED)+index
    seat=index%4
    try:
        signal.setitimer(signal.ITIMER_REAL,15)
        engine=gc.engine
        cfg=engine.b4.High.default_config();cfg.limit=30
        pod=[engine.b4.plan(seed,i)['kind'] for i in range(3)]
        class Bounded(gc.GcPilot):
            def add(self,*a,**kw):
                if sum(len(p.board) for p in self.players)>=300:
                    raise TimeoutError('300 permanent board budget')
                return super().add(*a,**kw)
        t=Bounded(['pilot',*pod],seed,cfg);t.setup();t.starting_seat=seat
        t.prepare_sideboard(engine.DATA,[engine.COMMANDER,*deck])
        result=engine.run_table(t,'B4',seat,cfg.limit,fixture='zurgo-seven-randomswap')
        return dict(index=index,seed=seed,seat=seat,**summarize(result))
    except TimeoutError as e:
        return dict(index=index,seed=seed,seat=seat,outcome='technical_limit',reason=str(e))
    except Exception:
        return dict(index=index,seed=seed,seat=seat,outcome='error',reason=traceback.format_exc())
    finally:
        signal.setitimer(signal.ITIMER_REAL,0)


def main():
    p=argparse.ArgumentParser();p.add_argument('--out',type=Path,required=True)
    p.add_argument('--workers',type=int,default=6);p.add_argument('--plan-only',action='store_true')
    a=p.parse_args()
    pre=check_selected_pool()
    gp=check_pool(ROOT,list(json.loads((gc.POOL/'oracle.json').read_text())),
                  ['projects/zurgo/pilot_validation.json'])
    if not pre['ready'] or not gp['ready']:raise SystemExit(f'Preflight: {pre} {gp}')
    deck,arms=build()
    manifest=dict(bracket='B4',baseline_seed=BASE_SEED,swap_seed=SWAP_SEED,
        design_seed=DESIGN_SEED,baseline_n=300,swap_games=700,card_in_n=300,
        max_attempts=CAP,seconds_per_game=15,board_limit=300,turn_limit=30,
        baseline_sha256=sha(deck),sources=sources(),incoming=IN,
        variants=[{k:v for k,v in arm.items() if k!='deck'} for arm in arms],
        metric_scope='Swap games only; baseline is an independent cohort',
        method='Three balanced random incoming and outgoing cards per variant; lands protected')
    a.out.mkdir(parents=True,exist_ok=True)
    if a.plan_only:
        print(json.dumps({k:manifest[k] for k in ('baseline_n','swap_games','card_in_n','max_attempts')}));return
    if (a.out/'manifest.json').exists():raise SystemExit('Output already exists')
    (a.out/'manifest.json').write_text(json.dumps(manifest,indent=2,ensure_ascii=False)+'\n')
    attempts=0
    with ProcessPoolExecutor(max_workers=a.workers,initializer=init) as pool:
        def collect(phase,variant,deck,target,offset,log):
            nonlocal attempts
            valid=0;index=offset
            while valid<target:
                size=min(target-valid,24)
                if attempts+size>CAP:raise RuntimeError('Total attempt budget exceeded')
                jobs=[(phase,i,deck) for i in range(index,index+size)]
                for row in pool.map(attempt,jobs,chunksize=1):
                    log.write(json.dumps(dict(variant=variant,**row),ensure_ascii=False)+'\n')
                    attempts+=1
                    if row['outcome']=='error':
                        log.flush();raise RuntimeError(row['reason'])
                    valid+=row['outcome'] in VALID
                index+=size
                if index-offset>target+25 and phase=='baseline':
                    raise RuntimeError('Baseline retry limit')
                if phase=='swap' and index-offset>target+25:
                    raise RuntimeError('Variant retry limit')
                log.flush()
            return index
        with gzip.open(a.out/'baseline.jsonl.gz','xt',encoding='utf8') as f:
            collect('baseline','baseline',deck,300,0,f)
        print('Baseline complete',attempts,flush=True)
        with gzip.open(a.out/'swaps.jsonl.gz','xt',encoding='utf8') as f:
            offset=0
            for arm in arms:
                # Each variant receives a disjoint seed range, including retries.
                collect('swap',arm['id'],arm['deck'],arm['games'],offset,f)
                offset+=arm['games']+26
                print(arm['id'],attempts,flush=True)
    (a.out/'complete.json').write_text(json.dumps(dict(attempts=attempts,valid_baseline=300,
        valid_swaps=700),indent=2)+'\n')


if __name__=='__main__':
    main()
