"""Replay the existing Recon review seeds with passive usage observations."""
import argparse
from collections import Counter
from multiprocessing import Pool
from pathlib import Path
import gzip
import json

import run_recon_review as review


def observed_table(*args, **kwargs):
    t=original_table(*args,**kwargs)
    g=t.g
    stats=Counter()
    g.usage_audit=stats
    cast, attacking=g.cast,g.attacking

    def observe_cast(n,plan,*a,**kw):
        if n!='Reconnaissance':
            return cast(n,plan,*a,**kw)
        # The payment plan describes the sources and floating mana left after
        # paying the cost, before the spell resolves. Restrictions may limit use.
        src,used,remaining,_=plan
        unused=[(opts,restriction) for i,(p,opts,restriction) in enumerate(src)
                if i not in used and p is not None and opts]
        capacity=len(remaining)+sum(max(map(len,opts)) for opts,r in unused if not r)
        before=len(g.cast_log)
        phase='postcombat' if g.combat_done else 'precombat'
        result=cast(n,plan,*a,**kw)
        if any(card==n for _,card in g.cast_log[before:]):
            stats['casts']+=1
            stats['casts_'+phase]+=1
            stats['casts_with_floating_mana']+=bool(remaining)
            stats['casts_with_unrestricted_capacity_left']+=capacity>0
            stats['unrestricted_capacity_left']+=capacity
        return result

    def observe_attacking(a,*args,**kwargs):
        present=g.has('Reconnaissance')
        label='present' if present else 'absent'
        stats['combat_'+label]+=1
        stats['attackers_'+label]+=len(a)
        stats['combat_with_attack_'+label]+=bool(a)
        return attacking(a,*args,**kwargs)

    g.cast=observe_cast
    g.attacking=observe_attacking
    return t

original_table=review.base.TaxTable

last_stats={}
factory=observed_table

def capture_table(*a,**kw):
    global last_stats
    t=factory(*a,**kw)
    last_stats=t.g.usage_audit
    return t

# observed_table calls original_table, so the capture layer is installed in play.
def play(job):
    global last_stats
    last_stats={}
    review.base.TaxTable=capture_table
    try:
        r=review.play(job)
        r['usage']=dict(last_stats)
        return r
    finally:review.base.TaxTable=original_table

def main():
    p=argparse.ArgumentParser()
    p.add_argument('--source',type=Path,required=True)
    p.add_argument('--out',type=Path,required=True)
    p.add_argument('--workers',type=int,default=8)
    a=p.parse_args()
    cfg=json.loads((a.source/'run.json').read_text())
    if cfg['status']!='finished':raise ValueError('Incomplete source')
    with gzip.open(a.source/'games.jsonl.gz','rt') as f:
        original={(r['arm'],r['index']):r for r in map(json.loads,f)}
    a.out.mkdir(parents=True,exist_ok=False)
    totals={arm:Counter() for arm in cfg['arms']}
    mismatches=[]
    with gzip.open(a.out/'games.jsonl.gz','wt') as f,Pool(a.workers) as pool:
        for r in pool.imap(play,original.keys(),chunksize=2):
            key=r['arm'],r['index']
            if r['outcome']!=original[key]['outcome']:mismatches.append(key)
            if r['outcome']=='error':raise RuntimeError(r['error'])
            totals[r['arm']].update(r.get('usage',{}))
            f.write(json.dumps(r,separators=(',',':'))+'\n')
    result=dict(source=str(a.source),games_per_arm=cfg['games_per_arm'],
                outcome_mismatches=mismatches,totals={k:dict(v) for k,v in totals.items()})
    (a.out/'summary.json').write_text(json.dumps(result,indent=2)+'\n')
    print(json.dumps(result,indent=2))

if __name__=='__main__':main()
