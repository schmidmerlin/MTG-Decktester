"""True-random five-card swaps for the Aragorn testboard, B3 and B4."""
import argparse, hashlib, json, random, sys, traceback, signal
from collections import Counter
from multiprocessing import Pool
from pathlib import Path

ROOT=Path(__file__).resolve().parents[3]
sys.path.insert(0,str(ROOT/'baseline_v06/engine'))
import testboard_cards
import run_current as common
import run_b3
import bridge
import draw_tracking, testboard_pilot

draw_tracking.install(bridge.Hero)
import re
for name in json.loads((ROOT/'projects/aragorn/testboard.json').read_text()):
    bridge.PIPS[name]=re.findall(r'\{([^}]+)\}',bridge.cost(name))
testboard_pilot.install()
original_main=tuple(common.zones['Maindeck'])
board=json.loads((ROOT/'projects/aragorn/testboard.json').read_text())
_original_roundtrip=bridge.Adapter.roundtrip
last_details={}

def capture(t,*a,**kw):
    global last_details
    result=_original_roundtrip(t,*a,**kw)
    last_details=draw_tracking.summarize(t.log)
    for n in t.g.initial:
        last_details.setdefault(n,dict(origin='opening',ordinal=None,source=None,turn=0))
    return result
bridge.Adapter.roundtrip=capture

def variants(seed=20261226,count=64,k=5):
    rng=random.Random(seed)
    assert not set(original_main)&set(board) and len(board)==len(set(board))
    for v in range(count):
        out=rng.sample(original_main,k);ins=rng.sample(board,k)
        yield dict(id=v,removed=out,added=ins)

def timeout_handler(signum, frame):
    raise TimeoutError("per-game time budget exceeded")

def task(job):
    signal.signal(signal.SIGALRM, timeout_handler)
    signal.alarm(15)
    try:
        result=simulate(job)
        if result.get('outcome')=='error' and 'TimeoutError: per-game time budget exceeded' in result.get('error',''):
            b,v,j=job
            return dict(bracket=b,variant=v['id'],seed=25100000+8*(j//4)+j%4,
                        outcome='limit',route='technical_time_budget')
        return result
    finally:
        signal.alarm(0)

def simulate(job):
    bracket,variant,index=job
    global last_details
    last_details={}
    main=list(original_main)
    if variant['id']>=0:
        for n in variant['removed']:main.remove(n)
        main.extend(variant['added'])
    assert len(main)==len(set(main))==99
    common.zones['Maindeck']=main
    bridge.MAIN_DECK=tuple(main)
    bridge.Hero.scenario_deck=tuple(main)
    try:
        r=(run_b3.one if bracket=='B3' else common.one)(index)
        if r['outcome']=='error' and 'BoardBudgetExceeded:' in r.get('error',''):
            r=dict(seed=r['seed'],outcome='limit',route='technical_board_budget')
        if r['outcome'] not in ('win','loss','draw'):
            return dict(bracket=bracket,variant=variant['id'],seed=r.get('seed'),
                        outcome=r['outcome'],error=r.get('error'),route=r.get('route'))
        return dict(bracket=bracket,variant=variant['id'],seed=r['seed'],outcome=r['outcome'],
                    round=r['round'],records=r['records'],access=last_details)
    except Exception:
        return dict(bracket=bracket,variant=variant['id'],outcome='error',error=traceback.format_exc())

def main():
    p=argparse.ArgumentParser()
    p.add_argument('--out',required=True,type=Path)
    p.add_argument('--variants',type=int,default=64)
    p.add_argument('--games',type=int,default=48)
    p.add_argument('--workers',type=int,default=4)
    p.add_argument('--resume-from',type=Path,help='Completed games from an interrupted identical run')
    a=p.parse_args()
    if not 1<=a.variants<=1000 or not 1<=a.games<=300: p.error('invalid sample size')
    sys.path.insert(0,str(ROOT/'tools'))
    from pool_readiness import check_pool
    validation=check_pool(ROOT,board,["tools/card_rules_registry.json",
                                          "projects/aragorn/pilot_validation.json"])
    if not validation['ready']:
        p.exit(2, "Pool validation failed:\n"+json.dumps(validation,indent=2)+"\n")
    a.out.mkdir(parents=True,exist_ok=False)
    prior={}
    if a.resume_from:
        assert json.loads((a.resume_from/'selection.json').read_text())==list(variants(count=a.variants))
        for line in (a.resume_from/'games.jsonl').open():
            r=json.loads(line);key=(r['bracket'],r['variant'],r.get('seed'))
            assert key not in prior and key[2] is not None
            prior[key]=r
    selection=list(variants(count=a.variants))
    (a.out/'selection.json').write_text(json.dumps(selection,indent=2))
    baseline=dict(id=-1,removed=[],added=[])
    jobs=((b,v,4000+(v['id']+1)*a.games+j) for v in [baseline,*selection]
          for j in range(a.games) for b in ('B3','B4'))
    def seed_for(j):return 25100000+8*(j//4)+j%4
    pending=(job for job in jobs if (job[0],job[1]['id'],seed_for(job[2])) not in prior)
    counts=Counter()
    with (a.out/'games.jsonl').open('x') as f,Pool(a.workers) as pool:
        for r in prior.values():
            counts[(r['bracket'],r['outcome'])]+=1
            f.write(json.dumps(r,separators=(',',':'))+'\n')
        for r in pool.imap(task,pending,chunksize=1):
            counts[(r['bracket'],r['outcome'])]+=1
            f.write(json.dumps(r,separators=(',',':'))+'\n')
    print(dict(counts),flush=True)
    if any(k[1]=='error' for k in counts):raise SystemExit(1)

if __name__=='__main__':main()
