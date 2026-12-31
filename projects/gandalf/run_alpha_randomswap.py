"""Frozen Alpha, random 2 nonland + 1 land replacement, 300 drawn per incoming card."""
import argparse
import csv
import gzip
import hashlib
import json
import random
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
from .audit import HERE, ROOT
from .alpha_pilot import AlphaPilot
from .run_fixed_b4 import GandalfB4
from .run_pool import observations
from .pool_review import legal_deck, GC, EXTRA_TURNS
from .diagnostic import b3
import b4
import schedule

class AlphaB4(AlphaPilot, GandalfB4):
    pass

def spec():
    folder=HERE/'alpha'
    deck=[l.strip()[2:] for l in (folder/'deck.txt').read_text().splitlines() if l.startswith('1 ')][1:]
    pool=[x['card'] for x in json.loads((folder/'testpool.json').read_text())['cards']]
    lands=[x['card'] for x in json.loads((folder/'land_candidates.json').read_text())]
    protected=json.loads((folder/'cut_protection.json').read_text())['protected']
    pilot=AlphaPilot()
    landcuts=[n for n in deck if pilot.is_land_option(n)]
    cuts=[n for n in deck if n not in landcuts and n not in protected]
    assert (len(deck),len(pool),len(lands),len(cuts),len(landcuts))==(99,25,11,24,39)
    assert not set(deck)&set(pool+lands) and legal_deck(deck)
    return deck,pool,lands,cuts,landcuts

def play(seed,seat,deck,bracket):
    if bracket=='B4':
        cfg=b4.High.default_config()
        pod=[b4.plan(seed,i)['kind'] for i in range(3)]
        t=AlphaB4(['pilot',*pod],seed=seed,config=cfg)
        t.setup()
    else:
        cfg=b3.calibrated()
        profiles=schedule.pod_for_game(seed,0,'balanced')[1:]
        t=AlphaPilot(['pilot',*profiles],seed=seed,config=cfg)
    t.load_deck(deck)
    order=[(j-seat)%4 for j in range(4)]
    for rnd in range(1,cfg.limit+1):
        t.round=rnd
        if bracket=='B4':
            t.begin_round()
        for i in order:
            if i not in t.live(): continue
            t.phase='main'
            if i==0:
                t.own_turn()
                while 0 in t.extra_turns and t.winner is None:
                    t.extra_turns.remove(0)
                    t.own_turn()
            else:
                t.start(i)
                t.develop(i)
                t.check()
                if t.winner is None: t.combat(i)
                if t.postcombat and t.winner is None and i in t.live():
                    t.phase='post'
                    t.develop(i)
            t.check()
            t.finish()
            if t.winner is not None: break
        if t.winner is not None: break
    return dict(outcome={None:'limit',-1:'draw',0:'win'}.get(t.winner,'loss'),round=t.round,events=t.log)

def batch(jobs):
    rows=[]
    for seed,seat,deck,bracket,added,removed in jobs:
        g=play(seed,seat,deck,bracket)
        seen=observations(g,set(deck)|{'Gandalf, Party Guest'})
        rows.append(dict(seed=seed,seat=seat,added=added,removed=removed,
            outcome=g['outcome'],round=g['round'],**{k:sorted(v) for k,v in seen.items()}))
    return rows

def choose(rng,deck,pool,lands,cuts,landcuts,counts):
    # Uniform among under-covered candidates, independent of outcomes.
    for _ in range(10000):
        def pick(xs,n):
            low=[x for x in xs if counts[x]<300]
            high=[x for x in xs if counts[x]>=300]
            rng.shuffle(low);rng.shuffle(high)
            return (low+high)[:n]
        add=pick(pool,2)+pick(lands,1)
        remove=rng.sample(cuts,2)+rng.sample(landcuts,1)
        new=[x for x in deck if x not in remove]+add
        if legal_deck(new):
            return new,add,remove
    raise RuntimeError('No legal swap found')

def main():
    ap=argparse.ArgumentParser()
    ap.add_argument('--bracket',choices=['B3','B4'],required=True)
    ap.add_argument('--out',type=Path,required=True)
    ap.add_argument('--workers',type=int,default=6)
    ap.add_argument('--seed',type=int,default=26031000)
    ap.add_argument('--benchmark',type=int,default=0)
    a=ap.parse_args()
    deck,pool,lands,cuts,landcuts=spec()
    if a.benchmark:
        import time
        start=__import__('time').monotonic()
        rng=random.Random(1)
        jobs=[]
        for i in range(a.benchmark):
            d,ad,rm=choose(rng,deck,pool,lands,cuts,landcuts,Counter())
            jobs.append((a.seed+i,i%4,d,a.bracket,ad,rm))
        r=batch(jobs)
        print(len(r),'games',__import__('time').monotonic()-start,Counter(x['outcome'] for x in r))
        return
    from tools.pool_readiness import check_pool
    gate=check_pool(ROOT,deck+pool+lands+['Gandalf, Party Guest'],[
      'projects/gandalf/pilot_validation.json','projects/gandalf/pool_validation.json',
      'projects/gandalf/fixed_baseline_validation.json','projects/gandalf/alpha/validation.json'])
    if not gate['ready']: raise RuntimeError(str(gate))
    a.out.mkdir(parents=True,exist_ok=False)
    rng=random.Random(a.seed ^ 0x4521)
    counts=Counter()
    total=0
    outcomes=Counter()
    names=['Gandalf, Party Guest']+deck+pool+lands
    stats={n:{k:[0,0] for k in ('drawn','played','t4','overall')} for n in names}
    identity=dict(bracket=a.bracket,seed=a.seed,swaps=[2,1],target_drawn=300,
       deck=deck,pool=pool,land_pool=lands,nonland_cuts=cuts,land_cuts=landcuts,
       selection='Uniform among under-300 incoming, random legal cuts without replacement per game',
       files={str(f.relative_to(ROOT)):hashlib.sha256(f.read_bytes()).hexdigest()
         for f in sorted(HERE.glob('*.py'))+list((HERE/'alpha').glob('*.json'))+
             list((ROOT/'baseline_v06/Lab').glob('*.py'))})
    (a.out/'run.json').write_text(json.dumps(identity,indent=2)+'\n')
    with gzip.open(a.out/'games.jsonl.gz','wt',compresslevel=3) as f, ProcessPoolExecutor(max_workers=a.workers) as executor:
        while any(counts[n]<300 for n in pool+lands):
            if total>=40000: raise RuntimeError('Safety cap reached before coverage')
            jobs=[]
            for i in range(100):
                d,ad,rm=choose(rng,deck,pool,lands,cuts,landcuts,counts)
                jobs.append((a.seed+total+i,(total+i)%4,d,a.bracket,ad,rm))
            chunks=[jobs[i:i+10] for i in range(0,100,10)]
            for rows in executor.map(batch,chunks):
                for row in rows:
                    total+=1
                    outcomes[row['outcome']]+=1
                    if row['outcome'] in ('win','loss','draw'):
                        for n in row['added']:
                            if n in row['drawn']: counts[n]+=1
                        present=(set(deck)-set(row['removed']))|set(row['added'])|{'Gandalf, Party Guest'}
                        for n in present:
                            stats[n]['overall'][0]+=1
                            stats[n]['overall'][1]+=row['outcome']=='win'
                        for k in ('drawn','played','t4'):
                            for n in row[k]:
                                stats[n][k][0]+=1
                                stats[n][k][1]+=row['outcome']=='win'
                    f.write(json.dumps(row,separators=(',',':'))+'\n')
            f.flush()
            if total%1000==0:
                print(a.bracket,total,'min drawn',min(counts[n] for n in pool+lands),'outcomes',dict(outcomes),flush=True)
    from .alpha_report import report
    report(a.out,identity,stats,counts,outcomes,total)

if __name__=='__main__': main()
