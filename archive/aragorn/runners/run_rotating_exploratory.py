"""Rotate individual exploratory slots after 3–4 natural draws.

Games already in flight retain their original deck. Completion order is
consumed in submission order for reproducibility at a fixed worker count.
The original maindeck is restored one slot at a time. Only card observations,
never wins or losses, influence rotation and retirement.
"""
import argparse,json,random,subprocess,sys,time
from collections import Counter,deque
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
import run_accepted_exploratory as r

def main():
    p=argparse.ArgumentParser()
    p.add_argument('--out',type=Path,required=True)
    p.add_argument('--workers',type=int,default=8)
    p.add_argument('--slots',type=int,default=8)
    p.add_argument('--visit',type=int,choices=(3,4),default=4)
    p.add_argument('--seed',type=int,default=20261228)
    p.add_argument('--max-games',type=int,default=20000)
    a=p.parse_args()
    if not 1<=a.workers<=32 or not 1<=a.slots<=20 or a.max_games<1:p.error('invalid parameters')
    if not r.validate()['ready']:p.error('pool validation failed')
    a.out=a.out.resolve();a.out.mkdir(parents=True,exist_ok=False)
    rng=random.Random(a.seed)
    main=list(r.base.engine.original_main);side=list(r.names)
    land=r.base.is_land
    totals={n:Counter() for n in side};active=[];visits={};next_visit=0
    selections=[];pending=deque();outcomes=Counter();scheduled=0
    def available():
        held={s['card'] for s in active}
        return [n for n in side if n not in held and
                (totals[n]['drawn']<100 or totals[n]['t4']<40)]
    def fresh(n):
        nonlocal next_visit
        used={s['removed'] for s in active}
        choices=[m for m in main if m not in used and land(m)==land(n)]
        if not choices:return None
        v=next_visit;next_visit+=1;visits[v]=0
        return dict(card=n,removed=rng.choice(choices),visit=v)
    def fill():
        while len(active)<a.slots:
            choices=available()
            if not choices:break
            rng.shuffle(choices)
            slot=next((s for n in choices if (s:=fresh(n)) is not None),None)
            if slot is None:break
            active.append(slot)
    fill()
    def snapshot():
        removed=[s['removed'] for s in active];added=[s['card'] for s in active]
        assert len(removed)==len(set(removed)) and sum(map(land,removed))==sum(map(land,added))
        v=dict(id=len(selections),removed=removed,added=added,
               deck_sha256=r.base.digest(sorted((set(main)-set(removed))|set(added))))
        selections.append(v)
        return v,[(s['card'],s['visit']) for s in active]
    current=snapshot()
    config=dict(status='running',bracket='B4',slots=a.slots,visit_draws=a.visit,
       drawn_target=100,t4_target=40,selection_seed=a.seed,workers=a.workers,
       pool=side,pool_sha256=r.base.digest(side),land_count=sum(map(land,main)),
       gc_limits=False,seed_index_start=100000,selection_method='rotating_individual_visits',
       in_flight_limit=a.workers)
    r.base.write_json(a.out/'run.json',config)
    def submit(pool):
        nonlocal scheduled
        v,visit=current
        index=100000+scheduled;scheduled+=1
        pending.append((pool.submit(r.base.engine.task,('B4',v,index)),visit))
    with (a.out/'games.jsonl').open('x',encoding='utf8') as f, ProcessPoolExecutor(a.workers) as pool:
        while len(pending)<a.workers and active and scheduled<a.max_games:submit(pool)
        while pending:
            future,visit=pending.popleft()
            result=future.result();o=result['outcome'];outcomes[o]+=1
            f.write(json.dumps(result,ensure_ascii=False,separators=(',',':'))+'\n')
            changed=False
            if o in ('win','loss','draw'):
                for n,vid in visit:
                    acc=result['access'].get(n)
                    if acc and acc['origin'] in ('opening','normal','extra'):
                        totals[n]['drawn']+=1
                        if acc['turn']<=4:totals[n]['t4']+=1
                        visits[vid]+=1
                for slot in list(active):
                    n=slot['card'];vid=slot['visit']
                    done=totals[n]['drawn']>=100 and totals[n]['t4']>=40
                    if not done and visits[vid]<a.visit:continue
                    active.remove(slot);changed=True
                    candidates=available()
                    if not done:candidates=[x for x in candidates if x!=n]
                    rng.shuffle(candidates)
                    replacement=next((s for x in candidates if (s:=fresh(x)) is not None),None)
                    if replacement is None and not done:
                        replacement=fresh(n)
                    if replacement is not None:active.append(replacement)
                if changed:
                    fill()
                    current=snapshot() if active else current
            if o=='error':
                config['status']='failed'
            if config['status']=='running' and active and scheduled<a.max_games:
                submit(pool)
    complete=all(c['drawn']>=100 and c['t4']>=40 for c in totals.values())
    config.update(status='finished' if complete and not outcomes['error'] else 'incomplete',
                  games_completed=sum(outcomes.values()),outcomes=dict(outcomes),
                  variants=len(selections),observation_counts={n:dict(c) for n,c in totals.items()})
    r.base.write_json(a.out/'selection.json',selections)
    r.base.write_json(a.out/'run.json',config)
    if config['status']!='finished':raise SystemExit('Incomplete run; inspect run.json')
    subprocess.run([sys.executable,str(Path(__file__).with_name('report_randomswap.py')),
        str(a.out),str(a.out/'report'),'--pool',str(r.ROOT/'projects/aragorn/accepted_exploratory_pool.json')],
        check=True,cwd=r.ROOT)
    print(json.dumps({k:config[k] for k in ['status','games_completed','outcomes','variants']}))

if __name__=='__main__':main()
