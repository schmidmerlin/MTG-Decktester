"""Read-only replay of the extension seeds, checking every game record.

Use the same historical checkout as run_extension.py. Supply the B3.jsonl
and B4.jsonl files produced by that script as the reference directory.
"""
import sys,json,collections,argparse
from pathlib import Path
from multiprocessing import Pool
root=Path(__file__).resolve().parents[3]
sys.path.insert(0,str(root/'projects/aragorn/tests'))
import run_current as b4, run_b3 as b3
from bridge import Adapter
assert b4.CONDITIONS['code_sha256']=='f0a758d4f9db84d490ebb7e6d511e8e14534daf5f9c581043eaea9fd8466f492'
assert b3.CONDITIONS['code_sha256']=='e533cad1bc51ed7d1cf2aeb89f3176223a97ec07c5ca9b6fdcf0037f94e211a8'
spend=Adapter.spend
targeted=Adapter.targeted
stats=None
def audit_spend(t,i,cost,why):
    result=spend(t,i,cost,why)
    if result and i and t.players[0].alive:
        stats['spend:'+str(why)]+=1
    return result
def audit_target(t,i,x,mode='exile'):
    if i:
        owner=t.owner(x)
        candidates=[z for z in t.pieces() if t.owner(z)!=i and t.legal(z,mode,i)]
        # Public board value, not a reconstruction of a specific spell's target restrictions.
        score=lambda z: t.importance(z,i) if hasattr(t,'importance') else t.value(z)
        pilot=[score(z) for z in candidates if t.owner(z)==0]
        others=[score(z) for z in candidates if t.owner(z)!=0]
        pmax=max(pilot,default=-1)
        omax=max(others,default=-1)
        tag='pilot' if owner==0 else 'other'
        phase='early' if t.round<=4 else 'later'
        stats['target:'+phase+':'+tag]+=1
        if pmax>omax:
            stats['pilot_highest:'+phase+':'+tag]+=1
        if pmax==omax and pmax>=0:
            stats['tie:'+phase+':'+tag]+=1
        if pmax>=0:
            stats['pilot_eligible:'+phase]+=1
    result=targeted(t,i,x,mode)
    if i and result:
        stats['success:'+('pilot' if owner==0 else 'other')]+=1
    return result
Adapter.spend=audit_spend
Adapter.targeted=audit_target
old={}
def task(item):
    global stats
    b,j=item
    stats=collections.Counter()
    g=(b3.one if b=='B3' else b4.one)(j)
    ref=old[b][g['seed']]
    if json.loads(json.dumps(g))!=ref:
        raise ValueError('Replay mismatch '+b+' '+str(g['seed']))
    return b,dict(stats)
if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('--reference-dir',required=True,type=Path)
    parser.add_argument('--out',required=True,type=Path)
    args=parser.parse_args()
    for b in ('B3','B4'):
        old[b]={g['seed']:g for g in map(json.loads,(args.reference_dir/(b+'.jsonl')).open())}
    totals={b:collections.Counter() for b in ('B3','B4')}
    games={b:collections.Counter() for b in totals}
    with Pool(4) as p:
        for b,c in p.imap(task,((b,j) for j in range(300,600) for b in totals),chunksize=2):
            totals[b].update(c);games[b].update(c.keys())
    out={b:dict(events=totals[b],games_with_event=games[b]) for b in totals}
    with args.out.open('x') as f:json.dump(out,f,indent=2)
