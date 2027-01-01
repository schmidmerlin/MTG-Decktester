"""Confirm a small set of disjoint multi-land changes against the final single-swap deck."""
import argparse,itertools
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
from . import run_land_sequential as s

def main():
    ap=argparse.ArgumentParser()
    ap.add_argument('--out',type=Path,required=True)
    a=ap.parse_args();root=a.out
    complete=s.read(root/'complete.json')
    if (root/'multi.json').exists():return
    deck=complete['final_deck']
    stage=len(complete['accepted'])
    rows=s.read(root/f'stage-{stage:02d}'/'screen.json')
    ranked=sorted(rows,key=lambda r:-r['delta_pp'])
    candidates=[];seen=set()
    for r in ranked:
        c=r['changes'][0]
        if c['incoming'] in seen or c['outgoing'] in seen:continue
        candidates.append(c);seen.update([c['incoming'],c['outgoing']])
        if len(candidates)==4:break
    vs=[]
    for k in (2,3,4):
        for cs in itertools.combinations(candidates,k):
            d=deck.copy()
            for c in cs:d[d.index(c['outgoing'])]=c['incoming']
            vs.append(dict(deck=d,changes=list(cs)))
    original=s.read(s.ROOT/'projects/zurgo/experiments/b4-36-retest-pool/list.json')['maindeck']
    vs.append(dict(deck=original,changes=[dict(comparison='original baseline')]))
    seed=6500000000
    with ProcessPoolExecutor(max_workers=2,initializer=s.init) as ex:
        ref=s.reference(ex,deck,seed,1000)
        results=list(ex.map(s.evaluate,[(v,ref,seed,1000) for v in vs]))
    s.dump(root/'multi.json',dict(reference_hash=s.sha(deck),seed=seed,n=1000,
        note='Exploratory combinations selected from final screen. Original baseline is compared to final deck.',results=results))
    print('Multi-swap results saved',flush=True)
if __name__=='__main__':main()
