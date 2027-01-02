"""Targeted N500 per card, balanced over the weakest eligible main slots."""
import argparse
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
import gzip
import json
from pathlib import Path
import signal
import time
import traceback

from . import run_current_main_n500 as base
from . import run_new_combat as previous
from .new_combat_rules import NewCombatPilot
from .sideboard_preflight import check_selected_pool
from tools.pool_readiness import check_pool

HERE = Path(__file__).parent
SEED = 9580000000
CAP = 5000
N = 500


def selection():
    import csv
    shortlist = json.loads((HERE/'next_test_shortlist.json').read_text())['candidates']
    ref = json.loads(previous.REFERENCE.read_text())
    with (previous.REFERENCE.parent/'cards.csv').open() as f:
        rows = list(csv.DictReader(f))
    eligible = [r for r in rows if r['origin']=='Main' and
                r['category'] not in ('Land','Commander') and
                r['card'] in ref['deck'] and int(r['drawn_n'] or 0)>=50]
    eligible.sort(key=lambda r:(float(r['drawn_wr']),r['card']))
    return ref, shortlist, eligible[:6]


def play(job):
    incoming, outgoing, index, deck = job
    seed, seat = SEED+index, index%4
    try:
        signal.setitimer(signal.ITIMER_REAL,15)
        engine=base.gc.engine
        cfg=engine.b4.High.default_config()
        cfg.limit=30
        pod=[engine.b4.plan(seed,j)['kind'] for j in range(3)]
        class Bounded(NewCombatPilot):
            def add(self,*a,**kw):
                if sum(len(p.board) for p in self.players)>=300:
                    raise TimeoutError('300 permanent board budget')
                return super().add(*a,**kw)
        t=Bounded(['pilot',*pod],seed,cfg)
        t.setup()
        t.starting_seat=seat
        t.prepare_sideboard(engine.DATA,[engine.COMMANDER,*deck])
        result=engine.run_table(t,'B4',seat,cfg.limit,fixture='zurgo-targeted-shortlist')
        events=result['events']
        triggers=Counter(e.get('ability') for e in events if e['event']=='trigger_resolved')
        return dict(incoming=incoming,outgoing=outgoing,index=index,seed=seed,seat=seat,
                    triggers=dict(triggers),**base.include_fetches(base.summarize(result),events,seat))
    except TimeoutError as e:
        return dict(incoming=incoming,outgoing=outgoing,index=index,seat=seat,
                    outcome='technical_limit',reason=str(e))
    except Exception:
        return dict(incoming=incoming,outgoing=outgoing,index=index,seat=seat,
                    outcome='error',reason=traceback.format_exc())
    finally:
        signal.setitimer(signal.ITIMER_REAL,0)


def main():
    p=argparse.ArgumentParser()
    p.add_argument('--out',type=Path,required=True)
    p.add_argument('--workers',type=int,default=8)
    p.add_argument('--execute',action='store_true')
    a=p.parse_args()
    ref,ins,weak=selection()
    outs=[r['card'] for r in weak]
    deck=ref['deck']
    assert len(deck)==99 and base.sha(deck)==ref['deck_sha256']
    assert len(ins)==len(outs)==6 and len(set(ins))==6
    assert not set(ins)&set(deck) and set(outs)<=set(deck)
    checks=[check_selected_pool(),check_pool(base.ROOT,ins,['projects/zurgo/randomswap_validation.json',
                                                           'projects/zurgo/new_combat_validation.json'])]
    if not all(c['ready'] for c in checks):
        raise SystemExit(str(checks))
    print('IN:',ins,'OUT:',[(r['card'],round(float(r['drawn_wr']),2)) for r in weak],flush=True)
    if not a.execute:
        print('Plan: 500 reference + 3000 variants, max 5000 attempts.')
        return
    a.out.mkdir(parents=True,exist_ok=False)
    manifest=dict(bracket='B4',reference=str(previous.REFERENCE.relative_to(base.ROOT)),
                  deck=deck,deck_sha256=base.sha(deck),incoming=ins,outgoing=outs,
                  outgoing_reference_drawn=[dict(card=r['card'],n=int(r['drawn_n']),
                                                wr=float(r['drawn_wr'])) for r in weak],
                  seed=SEED,target_per_card=N,attempt_cap=CAP,turn_limit=30,board_limit=300,
                  pilot='NewCombatPilot',sources=base.sources(),
                  method='Six IN and six OUT, 500 valid games per card. Cyclic allocation gives '
                         '83 or 84 games per pairing. Reference seeds and seats are shared. '
                         'Technical failures replaced with reserve seeds. Rank by WR Drawn.')
    (a.out/'manifest.json').write_text(json.dumps(manifest,indent=2,ensure_ascii=False)+'\n')
    attempts=0
    outcomes=Counter()
    started=time.monotonic()
    with ProcessPoolExecutor(max_workers=a.workers,initializer=previous.init) as pool, gzip.open(a.out/'games.jsonl.gz','wt') as f:
        def batch(jobs):
            nonlocal attempts
            if attempts+len(jobs)>CAP:
                raise RuntimeError('Attempt ceiling reached')
            attempts+=len(jobs)
            rows=[]
            for g in pool.map(play,jobs,chunksize=1):
                f.write(json.dumps(g,ensure_ascii=False)+'\n')
                outcomes[g['outcome']]+=1
                if g['outcome']=='error':
                    f.flush()
                    raise RuntimeError(g['reason'])
                rows.append(g)
            f.flush()
            return rows
        refs=[]
        index=0
        while len(refs)<530:
            size=min(24,530-len(refs))
            refs.extend(g['index'] for g in batch([(None,None,j,deck) for j in range(index,index+size)])
                        if g['outcome'] in base.VALID)
            index+=size
            if index>=650 and len(refs)<530:
                raise RuntimeError('Reference seed budget exhausted')
        primary,spares=refs[:N],refs[N:]
        for ni,n in enumerate(ins):
            decks={o:[n if x==o else x for x in deck] for o in outs}
            jobs=[(n,outs[(j+ni)%6],idx,decks[outs[(j+ni)%6]]) for j,idx in enumerate(primary)]
            rows=batch(jobs)
            good=Counter(g['outgoing'] for g in rows if g['outcome'] in base.VALID)
            used=set(primary)
            for o in outs:
                target=sum(j%6==(outs.index(o)-ni)%6 for j in range(N))
                while good[o]<target:
                    idx=next((idx for idx in spares if idx not in used),None)
                    if idx is None:
                        raise RuntimeError('Reserve exhausted')
                    used.add(idx)
                    g=batch([(n,o,idx,decks[o])])[0]
                    good[o]+=g['outcome'] in base.VALID
            assert sum(good.values())==N
            print(f'{ni+1}/6 {n}: {N} valid, attempts {attempts}',flush=True)
    complete=dict(attempts=attempts,outcomes=dict(outcomes),reference_valid=len(refs),
                  variant_valid=6*N,elapsed_seconds=round(time.monotonic()-started,2))
    (a.out/'complete.json').write_text(json.dumps(complete,indent=2)+'\n')
    print(complete,flush=True)


if __name__=='__main__':
    main()
