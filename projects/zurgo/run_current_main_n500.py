"""Combined Stridehangar / Sephiroth Zurgo B4 main, 300 valid games."""
import argparse
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
import gzip
import json
from pathlib import Path
import signal
import time
import traceback

from . import run_gc_explore as gc
from .tutor_review_rules import TutorPilot
BASE=Path(__file__).resolve().parent/'current_main.json'
from .run_b4_individual_grid import sha, sources
from .run_b3_presence import summarize, is_land
from .land_metrics import include_fetches
from .review_adapter import submitted
from .sideboard_preflight import load_pool, check_selected_pool
from tools.pool_readiness import check_pool

ROOT=Path(__file__).resolve().parents[2]
SEED=9480000000
TARGET=500
CAP=550
VALID={'win','loss','draw'}


def init():
    gc.init()
    gc.engine.DATA.update(json.loads((BASE.parent/'randomswap_candidates.json').read_text()))


def attempt(i):
    seed=SEED+i
    seat=i%4
    try:
        signal.setitimer(signal.ITIMER_REAL,15)
        engine=gc.engine
        cfg=engine.b4.High.default_config();cfg.limit=30
        pod=[engine.b4.plan(seed,j)['kind'] for j in range(3)]
        deck=json.loads(BASE.read_text())['maindeck']
        from .new_combat_rules import NewCombatPilot
        class Bounded(NewCombatPilot):
            def add(self,*a,**kw):
                if sum(len(p.board) for p in self.players)>=300:
                    raise TimeoutError('300 permanent board budget')
                return super().add(*a,**kw)
        t=Bounded(['pilot',*pod],seed,cfg);t.setup();t.starting_seat=seat
        t.prepare_sideboard(engine.DATA,[engine.COMMANDER,*deck])
        result=engine.run_table(t,'B4',seat,cfg.limit,fixture='zurgo-b4-current-main-n500')
        events=result['events']
        defense=sum(e['event']=='zurgo_draw_denial' for e in events)
        return dict(index=i,seed=seed,seat=seat,draw_denials=defense,
                    **include_fetches(summarize(result),events,seat))
    except TimeoutError as exc:
        return dict(index=i,seed=seed,seat=seat,outcome='technical_limit',reason=str(exc))
    except Exception:
        return dict(index=i,seed=seed,seat=seat,outcome='error',reason=traceback.format_exc())
    finally:
        signal.setitimer(signal.ITIMER_REAL,0)


def main():
    p=argparse.ArgumentParser();p.add_argument('--out',type=Path,required=True)
    p.add_argument('--workers',type=int,default=6);p.add_argument('--execute',action='store_true')
    a=p.parse_args()
    cfg=json.loads(BASE.read_text());deck=cfg['maindeck']
    data,_=submitted();data.update(load_pool()[3])
    data.update(json.loads((BASE.parent/'randomswap_candidates.json').read_text()))
    assert len(deck)==99 and cfg['lands']==36 and sha(deck)==cfg['deck_sha256']
    assert sum(is_land(n,data) for n in deck)==36
    combined_pre=check_pool(ROOT,['Stridehangar Automaton','Sephiroth, Fabled SOLDIER // Sephiroth, One-Winged Angel'],['projects/zurgo/pilot_validation.json'])
    if not combined_pre['ready']: raise SystemExit(str(combined_pre))
    additions_pre=check_pool(ROOT,['Winota, Joiner of Forces','Ranger-Captain of Eos'],
                             ['projects/zurgo/randomswap_validation.json'])
    if not additions_pre['ready']: raise SystemExit(str(additions_pre))
    pre=check_selected_pool()
    gc_pre=check_pool(ROOT,list(json.loads((gc.POOL/'oracle.json').read_text())),
                      ['projects/zurgo/pilot_validation.json'])
    if not pre['ready'] or not gc_pre['ready']: raise SystemExit(str((pre,gc_pre)))
    manifest=dict(bracket='B4',target=TARGET,max_attempts=CAP,seed=SEED,swaps=0,reference='projects/zurgo/current_main.json',
      deck_sha256=sha(deck),deck=deck,commander='Zurgo Stormrender',pilot='NewCombatPilot',
      defense='ZurgoDefenseRules',turn_limit=30,seconds_per_game=15,board_limit=300,
      sources=sources(),method='Unchanged baseline, seats rotate by attempt; valid games only.')
    if not a.execute:
        print('Preflight passed. 500 valid games, at most 550 attempts.');return
    a.out.mkdir(parents=True,exist_ok=False)
    (a.out/'manifest.json').write_text(json.dumps(manifest,indent=2,ensure_ascii=False)+'\n')
    counts=Counter();i=0;start=time.monotonic()
    with ProcessPoolExecutor(max_workers=a.workers,initializer=init) as pool, gzip.open(a.out/'games.jsonl.gz','xt') as f:
        while sum(counts[k] for k in VALID)<TARGET:
            valid=sum(counts[k] for k in VALID)
            size=min(24,TARGET-valid,CAP-i)
            if size<=0: raise RuntimeError('Attempt budget exhausted')
            for r in pool.map(attempt,range(i,i+size),chunksize=1):
                f.write(json.dumps(r,ensure_ascii=False)+'\n');counts[r['outcome']]+=1
                if r['outcome']=='error':
                    f.flush();raise RuntimeError(r['reason'])
            i+=size;f.flush()
            if i%120<size: print('Attempts',i,'valid',sum(counts[k] for k in VALID),flush=True)
    (a.out/'complete.json').write_text(json.dumps(dict(attempts=i,outcomes=dict(counts),
       valid=TARGET,seconds=time.monotonic()-start),indent=2)+'\n')
    print('Complete',dict(counts),flush=True)


if __name__=='__main__': main()
