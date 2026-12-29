"""B4 sideboard screening and balanced 20 x 20 paired individual swaps."""
import argparse
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
import csv
import hashlib
import json
from pathlib import Path
import random
import signal
import traceback

from .run_sideboard import game, BoardComplexityLimit
from .run_b3_presence import summarize, pick, is_land
from .sideboard_preflight import load_pool, check_selected_pool
from .review_adapter import submitted

ROOT = Path(__file__).resolve().parents[2]
VALID = {'win','loss','draw'}
SCREEN_SEED = 4200000000
GRID_SEED = 4300000000
LIMIT = 300


def alarm(signum, frame):
    raise TimeoutError('15 second game budget')


def play(v, seeds):
    old = signal.signal(signal.SIGALRM, alarm)
    rows = []
    try:
        for seed, seat in seeds:
            try:
                signal.setitimer(signal.ITIMER_REAL, 15)
                result = summarize(game('B4', seed, seat, v, board_limit=300))
                rows.append(dict(seed=seed, seat=seat, **result))
            except (BoardComplexityLimit, TimeoutError) as e:
                rows.append(dict(seed=seed, seat=seat, outcome='technical_limit', reason=str(e)))
            except Exception:
                rows.append(dict(seed=seed, seat=seat, outcome='error', error=traceback.format_exc()[-3000:]))
            finally:
                signal.setitimer(signal.ITIMER_REAL, 0)
    finally:
        signal.signal(signal.SIGALRM, old)
    return rows


def sha(obj):
    return hashlib.sha256(json.dumps(obj, ensure_ascii=False).encode()).hexdigest()


def write(path, obj):
    path.write_text(json.dumps(obj, ensure_ascii=False, indent=2)+'\n', encoding='utf8')


def sources():
    paths = list((ROOT/'projects/zurgo').glob('*.py'))
    paths += [ROOT/p for p in ('projects/zurgo/deck.txt','projects/zurgo/cards.json',
        'projects/zurgo/sideboard_cards.json','projects/zurgo/pilot_validation.json',
        'baseline_v06/Lab/core.py','baseline_v06/Lab/b4.py','baseline_v06/Lab/b3.py',
        'baseline_v06/Lab/pilot.py','baseline_v06/Lab/profile_answers.py')]
    return {str(p.relative_to(ROOT)):hashlib.sha256(p.read_bytes()).hexdigest() for p in sorted(set(paths))}


def screen(out, workers):
    pre = check_selected_pool()
    if not pre['ready']: raise ValueError(pre)
    zones, board, _, extra = load_pool()
    data,_ = submitted(); data.update(extra)
    main = zones['Maindeck']
    eligible = [n for n in main if not is_land(n,data)]
    cov = Counter()
    stats = {n:{k:Counter() for k in ('in','out','drawn','played','t4','tutored')} for n in board}
    outcomes, variants = Counter(), []
    out.mkdir(parents=True,exist_ok=False)
    write(out/'run.json',dict(bracket='B4',purpose='incoming screening',target_presence=300,
          swaps=6,block=40,seed=SCREEN_SEED,board_limit=300,timeout=15,sources=sources(),preflight=pre))
    with ProcessPoolExecutor(max_workers=workers) as ex, (out/'games.jsonl').open('x') as log, (out/'variants.jsonl').open('x') as vl:
        for start in range(0, 240, workers):
            jobs = []
            for i in range(start,start+workers):
                rng=random.Random(SCREEN_SEED+i)
                removed=rng.sample(eligible,6)
                weights={n:max(.01,(300-cov[n])/300) for n in board}
                inc,probs=pick(board,weights,rng,6)
                rep=dict(zip(removed,inc)); deck=[rep.get(n,n) for n in main]
                v=dict(id=i,**{'in':inc,'out':removed},maindeck=deck,sha256=sha(deck),probabilities=probs)
                seeds=[(SCREEN_SEED+100000+i*40+j,j%4) for j in range(40)]
                jobs.append((v,seeds))
            for (v,_),rows in zip(jobs,ex.map(play,[j[0] for j in jobs],[j[1] for j in jobs])):
                variants.append(v);vl.write(json.dumps(v)+'\n')
                for row in rows:
                    log.write(json.dumps(dict(variant=v['id'],**row))+'\n')
                    o=row['outcome'];outcomes[o]+=1
                    if o not in VALID: continue
                    for n in board:
                        state='in' if n in v['in'] else 'out'
                        stats[n][state]['n']+=1;stats[n][state]['wins']+=o=='win'
                        if state=='in':cov[n]+=1
                    for k in ('drawn','played','t4','tutored'):
                        for n in set(row[k]) & set(board):
                            stats[n][k]['n']+=1;stats[n][k]['wins']+=o=='win'
            log.flush();vl.flush()
            print('screen',len(variants),'variants, min in',min(cov[n] for n in board),flush=True)
            if outcomes['error']: raise RuntimeError('Screen errors; inspect games.jsonl')
            if min(cov[n] for n in board)>=300: break
    result=dict(outcomes=dict(outcomes),stats={n:{k:dict(v) for k,v in s.items()} for n,s in stats.items()},
                variants=len(variants),target_reached=min(cov[n] for n in board)>=300)
    write(out/'summary.json',result)


def rate(c):
    return c.get('wins',0)/c['n'] if c.get('n',0) else None


def select_grid(screen_dir):
    screen_data=json.loads((screen_dir/'summary.json').read_text())
    if not screen_data['target_reached']:raise ValueError('Incomplete screen')
    ss=screen_data['stats']
    # Rank both presence differential and recorded access WR. Equal weight.
    delta={n:rate(s['in'])-rate(s['out']) for n,s in ss.items()}
    drawn={n:rate(s['drawn']) for n,s in ss.items() if s['drawn'].get('n',0)>=20}
    def ranks(d):return {n:i for i,n in enumerate(sorted(d,key=lambda n:(-d[n],n)),1)}
    rd,rr=ranks(delta),ranks(drawn)
    incoming=sorted(drawn,key=lambda n:(rd[n]+rr[n],rd[n],n))[:20]
    old=[{r['card']:r for r in csv.DictReader((ROOT/'projects/zurgo/results'/f/'cards.csv').open())}
         for f in ('n300-b4','n300-retest-b4')]
    data,z=submitted()
    main=[n for n in z['Maindeck'] if not is_land(n,data)]
    def wr(n,k):
        N=sum(int(d[n][k+'_n']) for d in old)
        return sum(int(d[n][k+'_wins']) for d in old)/N if N else 1
    outgoing=sorted(main,key=lambda n:(wr(n,'drawn'),wr(n,'t4'),n))[:20]
    return incoming,outgoing,dict(incoming={n:dict(delta=delta[n],drawn=drawn[n],delta_rank=rd[n],drawn_rank=rr[n]) for n in incoming},
                                  outgoing={n:dict(drawn=wr(n,'drawn'),t4=wr(n,'t4')) for n in outgoing})


def grid(screen_dir,out,workers):
    pre=check_selected_pool()
    if not pre['ready']:raise ValueError(pre)
    sm=json.loads((screen_dir/'run.json').read_text())
    if sm['sources']!=sources():raise ValueError('Sources changed since screening')
    inc,exc,basis=select_grid(screen_dir)
    zones,board,_,extra=load_pool();data,_=submitted();data.update(extra)
    main=zones['Maindeck']
    gc={c['name']:c for c in json.loads((ROOT/'projects/aragorn/gc_pool.json').read_text())['cards']}
    variants=[dict(id='baseline',maindeck=main,sha256=sha(main))]
    for a in inc:
        for b in exc:
            deck=[a if n==b else n for n in main]
            assert len(deck)==99 and deck.count(a)==1 and b not in deck
            assert sum(n in gc for n in deck+zones['Commander'])<=6
            assert sum(n in gc and gc[n]['permanent_fast_mana'] for n in deck)<=3
            variants.append(dict(id=f'{inc.index(a):02d}-{exc.index(b):02d}',**{'in':a,'out':b},
                                 maindeck=deck,sha256=sha(deck)))
    out.mkdir(parents=True,exist_ok=False)
    write(out/'run.json',dict(bracket='B4',games_per_variant=300,seed=GRID_SEED,
        seats='index modulo 4',sources=sources(),gc_snapshot='projects/aragorn/gc_pool.json',
        selection=basis,preflight=pre,board_limit=300,timeout=15,
        method='20 x 20 individual swaps, paired seeds and seats, baseline once'))
    write(out/'variants.json',variants)
    seeds=[(GRID_SEED+i,i%4) for i in range(300)]
    # Small chunks allow checkpoints and balanced worker utilization.
    tasks=[(v,j,seeds[j:j+10]) for v in variants for j in range(0,300,10)]
    with ProcessPoolExecutor(max_workers=workers) as ex,(out/'games.jsonl').open('x') as log:
        for count,((v,j,_),rows) in enumerate(zip(tasks,ex.map(play,[t[0] for t in tasks],[t[2] for t in tasks],chunksize=1)),1):
            for row in rows:
                log.write(json.dumps(dict(variant=v['id'],**row))+'\n')
                if row['outcome']=='error':
                    log.flush()
                    raise RuntimeError(f"Game error in {v['id']}: {row['error']}")
            if count%30==0:
                log.flush();print('grid variants',count//30,'/',len(variants),flush=True)
    write(out/'complete.json',dict(tasks=len(tasks),variants=len(variants)))


def main():
    p=argparse.ArgumentParser();p.add_argument('mode',choices=('screen','grid'));p.add_argument('--out',type=Path,required=True)
    p.add_argument('--screen',type=Path);p.add_argument('--workers',type=int,default=8);a=p.parse_args()
    if a.mode=='screen':screen(a.out,a.workers)
    else:grid(a.screen,a.out,a.workers)

if __name__=='__main__':main()
