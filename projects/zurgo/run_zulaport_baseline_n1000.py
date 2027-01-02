"""N1000 baseline of the latest tested Zurgo B4 list."""
import argparse
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
import gzip
import json
from pathlib import Path
import signal
import traceback

from . import run_current_main_n500 as base
from .sideboard_preflight import check_selected_pool
from tools.pool_readiness import check_pool

SEED=9530000000
TARGET=1000
CAP=1100


REFERENCE=base.ROOT/'projects/zurgo/results/2027-01-02-b4-zulaport-full-n500/manifest.json'


def deck_list():
    ref=json.loads(REFERENCE.read_text())
    deck=ref['deck']
    assert base.sha(deck)==ref['deck_sha256'] and len(deck)==99
    assert deck.count('Zulaport Cutthroat')==1 and 'Warren Soultrader' not in deck
    return deck


def attempt(i):
    seed,seat=SEED+i,i%4
    try:
        signal.setitimer(signal.ITIMER_REAL,15)
        engine=base.gc.engine
        cfg=engine.b4.High.default_config();cfg.limit=30
        pod=[engine.b4.plan(seed,j)['kind'] for j in range(3)]
        class Bounded(base.TutorPilot):
            def add(self,*a,**kw):
                if sum(len(p.board) for p in self.players)>=300:
                    raise TimeoutError('300 permanent board budget')
                return super().add(*a,**kw)
        t=Bounded(['pilot',*pod],seed,cfg);t.setup();t.starting_seat=seat
        t.prepare_sideboard(engine.DATA,[engine.COMMANDER,*deck_list()])
        result=engine.run_table(t,'B4',seat,cfg.limit,fixture='zurgo-zulaport-baseline-n1000')
        events=result['events']
        return dict(index=i,seed=seed,seat=seat,
            draw_denials=sum(e['event']=='zurgo_draw_denial' for e in events),
            **base.include_fetches(base.summarize(result),events,seat))
    except TimeoutError as e:
        return dict(index=i,seed=seed,seat=seat,outcome='technical_limit',reason=str(e))
    except Exception:
        return dict(index=i,seed=seed,seat=seat,outcome='error',reason=traceback.format_exc())
    finally:
        signal.setitimer(signal.ITIMER_REAL,0)


def main():
    p=argparse.ArgumentParser()
    p.add_argument('--out',type=Path,required=True)
    p.add_argument('--workers',type=int,default=6)
    p.add_argument('--execute',action='store_true')
    a=p.parse_args()
    deck=deck_list()
    assert len(deck)==99
    checks=[check_selected_pool(),check_pool(base.ROOT,['Zulaport Cutthroat'],
            ['projects/zurgo/pilot_validation.json'])]
    if not all(c['ready'] for c in checks):raise SystemExit(str(checks))
    if not a.execute:
        print('Preflight passed. 1000 valid B4 games, max 1100 attempts.');return
    a.out.mkdir(parents=True,exist_ok=False)
    manifest=dict(bracket='B4',target=TARGET,max_attempts=CAP,seed=SEED,
        reference=str(REFERENCE.relative_to(base.ROOT)),commander='Zurgo Stormrender',
        deck=deck,deck_sha256=base.sha(deck),swaps=0,pilot='TutorPilot',sources=base.sources(),
        turn_limit=30,seconds_per_game=15,board_limit=300,
        method='Latest tested Zulaport-for-Warren list, no further swaps. Ranger cards remain on testboard.')
    (a.out/'manifest.json').write_text(json.dumps(manifest,indent=2,ensure_ascii=False)+'\n')
    counts=Counter();i=0
    with ProcessPoolExecutor(max_workers=a.workers,initializer=base.init) as pool, gzip.open(a.out/'games.jsonl.gz','wt') as f:
        while sum(counts[k] for k in base.VALID)<TARGET:
            size=min(24,TARGET-sum(counts[k] for k in base.VALID),CAP-i)
            if size<=0:raise RuntimeError('Attempt budget exhausted')
            for g in pool.map(attempt,range(i,i+size),chunksize=1):
                f.write(json.dumps(g,ensure_ascii=False)+'\n');counts[g['outcome']]+=1
                if g['outcome']=='error':
                    f.flush();raise RuntimeError(g['reason'])
            i+=size;f.flush()
            if i%120<size:print('Attempts',i,'valid',sum(counts[k] for k in base.VALID),flush=True)
    (a.out/'complete.json').write_text(json.dumps(dict(attempts=i,outcomes=dict(counts),valid=TARGET),indent=2)+'\n')
    print('Complete',dict(counts))


if __name__=='__main__':main()
