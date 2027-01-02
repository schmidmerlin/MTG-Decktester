"""Approved B4 card-level randomswap. Each IN gets 300, each OUT 50 per IN."""
import argparse
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
import gzip
import json
from pathlib import Path
import random
import signal
import time
import traceback
from . import run_current_main_n500 as base
from .randomswap_rules import RandomswapPilot
from .sideboard_preflight import check_selected_pool
from tools.pool_readiness import check_pool

HERE=Path(__file__).parent
REFERENCE=HERE/'results/2027-01-02-b4-zulaport-baseline-n1000/manifest.json'
IN=['Welcoming Vampire','Kira Nerys, Firebrand','Mirkwood Bats','Winota, Joiner of Forces',
    'Impact Tremors','Mardu Ascendancy','Alesha, Who Smiles at Death','Goldnight Commander',
    'Warren Soultrader','Ranger-Captain of Eos','Mayhem Devil','Clever Concealment',
    'Yawgmoth, Thran Physician','Mondrak, Glory Dominus']
OUT=['Endless Foot Assault','Phyrexian Altar','Gamble','Myrel, Shield of Argive',
     "Warleader's Call",'Viscera Seer']
SEED=9560000000
CAP=5000


def init():
    base.init()
    base.gc.engine.DATA.update(json.loads((HERE/'randomswap_candidates.json').read_text()))


def play(job):
    incoming,outgoing,index,deck=job
    seed,seat=SEED+index,index%4
    try:
        signal.setitimer(signal.ITIMER_REAL,15)
        engine=base.gc.engine
        cfg=engine.b4.High.default_config();cfg.limit=30
        pod=[engine.b4.plan(seed,j)['kind'] for j in range(3)]
        class Bounded(RandomswapPilot):
            def add(self,*a,**kw):
                if sum(len(p.board) for p in self.players)>=300:
                    raise TimeoutError('300 permanent board budget')
                return super().add(*a,**kw)
        t=Bounded(['pilot',*pod],seed,cfg);t.setup();t.starting_seat=seat
        t.prepare_sideboard(engine.DATA,[engine.COMMANDER,*deck])
        result=engine.run_table(t,'B4',seat,cfg.limit,fixture='zurgo-card-randomswap')
        events=result['events']
        usage=Counter(e.get('ability') for e in events if e['event']=='trigger_resolved')
        actions=Counter(e['event'] for e in events if e['event'] in
            ('winota_hit','winota_miss','alesha_return','kira_enter_attacking','mardu_ascendancy_sacrifice'))
        return dict(incoming=incoming,outgoing=outgoing,index=index,seed=seed,seat=seat,
                    usage={n:usage[n] for n in IN if usage[n]},actions=dict(actions),
                    **base.include_fetches(base.summarize(result),events,seat))
    except TimeoutError as e:
        return dict(incoming=incoming,outgoing=outgoing,index=index,seed=seed,seat=seat,
                    outcome='technical_limit',reason=str(e))
    except Exception:
        return dict(incoming=incoming,outgoing=outgoing,index=index,seed=seed,seat=seat,
                    outcome='error',reason=traceback.format_exc())
    finally:
        signal.setitimer(signal.ITIMER_REAL,0)


def main():
    p=argparse.ArgumentParser()
    p.add_argument('--out',type=Path,required=True)
    p.add_argument('--workers',type=int,default=8)
    p.add_argument('--execute',action='store_true')
    a=p.parse_args()
    ref=json.loads(REFERENCE.read_text());deck=ref['deck']
    assert len(deck)==99 and base.sha(deck)==ref['deck_sha256']
    assert len(set(IN))==14 and not set(IN)&set(deck) and set(OUT)<=set(deck)
    checks=[check_selected_pool(),check_pool(base.ROOT,IN,['projects/zurgo/randomswap_validation.json'])]
    if not all(c['ready'] for c in checks):raise SystemExit(str(checks))
    if not a.execute:
        print('Preflight passed. 300 reference + 14 x 300 swaps; 5000 attempt ceiling.');return
    a.out.mkdir(parents=True,exist_ok=False)
    manifest=dict(bracket='B4',reference=str(REFERENCE.relative_to(base.ROOT)),deck=deck,
        deck_sha256=base.sha(deck),incoming=IN,outgoing=OUT,seed=SEED,
        target_per_in=300,target_per_out_analysis=300,attempt_cap=CAP,seconds_per_game=15,
        turn_limit=30,board_limit=300,pilot='RandomswapPilot',sources=base.sources(),
        method='Each IN has 50 valid replacements per OUT. OUT has 700 pooled observations; '
               'a preassigned balanced 300 subset is used for the primary OUT analysis. '
               'Shared reference seeds and seats; subsequent random events may diverge.')
    (a.out/'manifest.json').write_text(json.dumps(manifest,indent=2,ensure_ascii=False)+'\n')
    started=time.monotonic();attempts=0;counts=Counter();baseline={}
    variants={n:[] for n in IN}
    with ProcessPoolExecutor(max_workers=a.workers,initializer=init) as pool, gzip.open(a.out/'games.jsonl.gz','wt') as f:
        def batch(jobs):
            nonlocal attempts
            if attempts+len(jobs)>CAP:raise RuntimeError('5000 attempt ceiling reached')
            attempts+=len(jobs)
            rows=[]
            for g in pool.map(play,jobs,chunksize=1):
                f.write(json.dumps(g,ensure_ascii=False)+'\n')
                counts[g['outcome']]+=1
                rows.append(g)
                if g['outcome']=='error':
                    f.flush();raise RuntimeError(g['reason'])
            f.flush()
            return rows
        index=0
        while len(baseline)<330:
            size=min(24,330-len(baseline))
            for g in batch([(None,None,j,deck) for j in range(index,index+size)]):
                if g['outcome'] in base.VALID:baseline[g['index']]=g
            index+=size
            if index>=400 and len(baseline)<330:raise RuntimeError('Reference seed budget exhausted')
        indices=list(baseline);primary=indices[:300];spares=indices[300:]
        for ni,n in enumerate(IN):
            pending=[]
            decks={}
            for cut in OUT:
                d=deck.copy();d[d.index(cut)]=n;decks[cut]=d
            assigned={cut:[idx for j,idx in enumerate(primary) if (j+ni)%6==k]
                      for k,cut in enumerate(OUT)}
            for cut in OUT:
                pending.extend((n,cut,idx,decks[cut]) for idx in assigned[cut])
            rows=batch(pending)
            good={cut:[] for cut in OUT};used={cut:set(assigned[cut]) for cut in OUT}
            for g in rows:
                if g['outcome'] in base.VALID:good[g['outgoing']].append(g)
            for cut in OUT:
                missing=50-len(good[cut])
                if missing:
                    choices=[idx for idx in spares if idx not in used[cut]]
                    if len(choices)<missing:raise RuntimeError('Variant spare seeds exhausted')
                    for g in batch([(n,cut,idx,decks[cut]) for idx in choices[:missing]]):
                        if g['outcome'] in base.VALID:good[cut].append(g)
                if len(good[cut])!=50:raise RuntimeError('Variant technical failures exceed reserve')
            variants[n]=[g for cut in OUT for g in good[cut]]
            print(f'{ni+1}/{len(IN)} {n}: 300 valid; attempts {attempts}; elapsed {time.monotonic()-started:.1f}s',flush=True)
    complete=dict(attempts=attempts,outcomes=dict(counts),reference_valid=len(baseline),
                  variant_valid=sum(map(len,variants.values())),elapsed_seconds=round(time.monotonic()-started,2))
    (a.out/'complete.json').write_text(json.dumps(complete,indent=2)+'\n')
    print(complete,flush=True)


if __name__=='__main__':main()
