"""B4 paired 1:1 land and mana experiments. Checkpoint every completed variant."""
import argparse
from collections import Counter
from concurrent.futures import ProcessPoolExecutor, as_completed
import hashlib
import json
import math
from pathlib import Path
import signal
import traceback
from .mana_matrix_rules import ManaMatrixB4
from .playable_adapter import b4, run_table
from .review_adapter import submitted
from .run_b4_individual_grid import sources, sha
from .run_b3_presence import summarize, is_land
from .land_metrics import include_fetches
from .sideboard_preflight import load_pool, check_selected_pool

ROOT=Path(__file__).resolve().parents[2]
POOL=ROOT/'projects/zurgo/experiments/mana-matrix'
N=300
SEED=5900000000
VALID={'win','loss','draw'}
DATA=None
COMMANDER=None

def init_worker():
    global DATA,COMMANDER
    data,zones=submitted();_,_,_,extra=load_pool();data.update(extra)
    data.update(json.loads((POOL/'oracle.json').read_text()))
    DATA=data;COMMANDER=zones['Commander'][0]

def alarm(*_):
    raise TimeoutError('15 second game budget')

def play(deck,seed,seat):
    cfg=b4.High.default_config();cfg.limit=30
    pod=[b4.plan(seed,i)['kind'] for i in range(3)]
    class Bounded(ManaMatrixB4):
        def add(self,*a,**kw):
            if sum(len(p.board) for p in self.players)>=300:
                raise TimeoutError('300 permanent board budget')
            return super().add(*a,**kw)
    t=Bounded(['pilot',*pod],seed,cfg);t.setup();t.starting_seat=seat
    t.prepare_sideboard(DATA,[COMMANDER,*deck])
    result=run_table(t,'B4',seat,cfg.limit,fixture='zurgo-mana-matrix')
    events=result['events']
    return include_fetches(summarize(result),events,result['seat'])

def attempt(deck,i):
    try:
        signal.setitimer(signal.ITIMER_REAL,15)
        return play(deck,SEED+i,i%4)
    except TimeoutError as e:
        return dict(outcome='technical_limit',reason=str(e))
    except Exception:
        return dict(outcome='error',reason=traceback.format_exc())
    finally:
        signal.setitimer(signal.ITIMER_REAL,0)

def run_reference(deck):
    signal.signal(signal.SIGALRM,alarm)
    return [attempt(deck,i) for i in range(N+100)]

def measure(job):
    signal.signal(signal.SIGALRM,alarm)
    v,reference=job
    selected=[];outcomes=Counter();fetch_counts=Counter();metrics={k:Counter() for k in ('drawn','played','t4','tutored')}
    for i,ref in enumerate(reference):
        r=attempt(v['maindeck'],i);outcomes[r['outcome']]+=1
        if r['outcome']=='error':raise RuntimeError(v['id']+': '+r['reason'])
        if r['outcome'] not in VALID or ref['outcome'] not in VALID:continue
        win=r['outcome']=='win';rw=ref['outcome']=='win'
        for n in set(r.get('fetched',[])) & {v['incoming'],v['outgoing']}:fetch_counts[n]+=1
        selected.append((i,int(win),int(rw)))
        for k in metrics:
            for n in set(r.get(k,[])) & {v['incoming'],v['outgoing']}:
                metrics[k][n+'|n']+=1;metrics[k][n+'|wins']+=win
        if len(selected)==N:break
    if len(selected)!=N:raise RuntimeError(v['id']+': insufficient valid pairs')
    ds=[a-b for _,a,b in selected];d=sum(ds)/N
    se=math.sqrt(sum((x-d)**2 for x in ds)/(N-1)/N)
    return dict(id=v['id'],incoming=v['incoming'],outgoing=v['outgoing'],group=v['group'],
        n=N,wins=sum(a for _,a,b in selected),reference_wins=sum(b for _,a,b in selected),
        delta_pp=100*d,lo_pp=100*(d-1.96*se),hi_pp=100*(d+1.96*se),
        paired_indices=[i for i,_,_ in selected],outcomes=dict(outcomes),
        metrics={k:dict(c) for k,c in metrics.items()},land_fetch_games=dict(fetch_counts))

def build():
    cfg=json.loads((ROOT/'projects/zurgo/experiments/b4-36-retest-pool/list.json').read_text())
    pool=json.loads((POOL/'pool.json').read_text());oracle=json.loads((POOL/'oracle.json').read_text())
    data,_=submitted();_,_,_,extra=load_pool();data.update(extra);data.update(oracle)
    deck=cfg['maindeck']
    lands=list(dict.fromkeys(n for n in deck if is_land(n,data)))
    assert len(lands)==32 and cfg['lands']==36
    mana=['Sol Ring','Arcane Signet','Talisman of Hierarchy','Talisman of Conviction','Dark Ritual']
    result=[]
    for group,outs,ins in [('land',lands,pool['lands']),('mana',mana,pool['mana'])]:
        for cut in outs:
            for inc in ins:
                assert deck.count(cut)>=1 and inc not in deck
                d=deck.copy();d[d.index(cut)]=inc
                result.append(dict(id=f'{group}-{len(result):03d}',incoming=inc,outgoing=cut,
                                   group=group,maindeck=d))
    assert len(result)==734
    return deck,result

def main():
    p=argparse.ArgumentParser();p.add_argument('--out',type=Path,required=True)
    p.add_argument('--workers',type=int,default=8);p.add_argument('--preflight-only',action='store_true')
    a=p.parse_args()
    import unittest
    suite=unittest.defaultTestLoader.loadTestsFromName('projects.zurgo.mana_matrix_tests')
    if not unittest.TextTestRunner(verbosity=1).run(suite).wasSuccessful():raise SystemExit('Mana tests failed')
    check=check_selected_pool()
    if not check['ready']:raise SystemExit(str(check))
    deck,variants=build()
    if a.preflight_only:
        print('Preflight passed:',len(variants),'variants',flush=True);return
    manifest=dict(n=N,seed=SEED,bracket='B4',land_metric_schema='fetch-inclusive-v1',sources=sources() | {'baseline_v06/engine/conditional_land_rules.py':hashlib.sha256((ROOT/'baseline_v06/engine/conditional_land_rules.py').read_bytes()).hexdigest()},baseline_hash=sha(deck),
        pool_hash=hashlib.sha256((POOL/'pool.json').read_bytes()+(POOL/'oracle.json').read_bytes()).hexdigest(),
        variants=[{k:v for k,v in q.items() if k!='maindeck'}|{'hash':sha(q['maindeck'])} for q in variants])
    a.out.mkdir(parents=True,exist_ok=True)
    mf=a.out/'run.json'
    if mf.exists():
        if json.loads(mf.read_text())!=manifest:raise SystemExit('Manifest mismatch')
    else:mf.write_text(json.dumps(manifest,indent=2)+'\n')
    refpath=a.out/'reference.json'
    if refpath.exists():reference=json.loads(refpath.read_text())
    else:
        init_worker();reference=run_reference(deck)
        if any(r['outcome']=='error' for r in reference):raise RuntimeError('Reference error')
        refpath.write_text(json.dumps(reference)+'\n')
    logpath=a.out/'results.jsonl';done=set()
    if logpath.exists():
        for line in logpath.open():done.add(json.loads(line)['id'])
    pending=[v for v in variants if v['id'] not in done]
    with ProcessPoolExecutor(max_workers=a.workers,initializer=init_worker) as ex, logpath.open('a') as log:
        futures=[ex.submit(measure,(v,reference)) for v in pending]
        for f in as_completed(futures):
            r=f.result();log.write(json.dumps(r,ensure_ascii=False)+'\n');log.flush()
            done.add(r['id'])
            if len(done)%10==0:print('completed variants',len(done),'/',len(variants),flush=True)
    (a.out/'complete.json').write_text(json.dumps(dict(variants=len(done),n=N))+'\n')
if __name__=='__main__':main()
