"""Run indices 300..599 with the historical simulation fingerprint.

Reproduce in an isolated checkout with baseline_v06/Lab/run_report.py restored
from a3edcfebff48. The historical fingerprint includes reporting files.
No opponent or pilot rules are changed by the diagnostic observer.
"""
import sys, json, collections, argparse
from pathlib import Path
from multiprocessing import Pool
root=Path(__file__).resolve().parents[3]
sys.path.insert(0,str(root/'projects/aragorn/tests'))
import run_current as b4
import run_b3 as b3
from bridge import Adapter
expected={'B3':'e533cad1bc51ed7d1cf2aeb89f3176223a97ec07c5ca9b6fdcf0037f94e211a8',
          'B4':'f0a758d4f9db84d490ebb7e6d511e8e14534daf5f9c581043eaea9fd8466f492'}
assert b3.CONDITIONS['code_sha256']==expected['B3']
assert b4.CONDITIONS['code_sha256']==expected['B4']
original=Adapter.roundtrip
captured=None
def capture(t,*args,**kwargs):
    global captured
    result=original(t,*args,**kwargs)
    c=collections.Counter()
    for e in t.log:
        event=e['event']
        rnd=e.get('round',99)
        period='early' if rnd<=4 else 'later'
        player=e.get('player')
        key=None
        if event=='wipe' and player!=0: key='opponent_wipe'
        elif event=='loss' and e.get('owner')==0 and e.get('actor',0)!=0:
            key='pilot_loss_'+str(e.get('cause'))+'_'+str(e.get('mode'))
        elif event=='pilot_loss': key='pilot_permanent_lost_'+str(e.get('mode'))
        elif event=='countered' and player==0: key='pilot_countered'
        elif event=='combo_attempt' and player!=0: key='opponent_combo_attempt'
        elif event=='combo_stopped' and player!=0: key='opponent_combo_stopped_by_'+str(e.get('by','unknown'))
        elif event=='combo_answer': key='pilot_combo_answer'
        elif event=='defend': key='pilot_defend_'+str(e.get('name'))
        elif event=='drawcard' and e.get('source')=='Esper Sentinel': key='sentinel_extra_draw'
        elif event=='accesscard' and e.get('source')=='tutor': key='pilot_tutor_'+str(e.get('card'))
        elif event=='mana' and player!=0 and e.get('reason') in ('remove','wipe','counter'):
            key='opponent_mana_'+e['reason']
        if key:c[period+':'+key]+=1
    captured=dict(c)
    return result
Adapter.roundtrip=capture
def task(item):
    global captured
    bracket,j=item
    captured=None
    game=(b3.one if bracket=='B3' else b4.one)(j)
    return bracket,game,captured
if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('--out',required=True,type=Path)
    args=parser.parse_args()
    args.out.mkdir(parents=True,exist_ok=False)
    files={b:(args.out/(b+'.jsonl')).open('x') for b in expected}
    diag={b:(args.out/(b+'_diagnostics.jsonl')).open('x') for b in expected}
    counts=collections.Counter()
    try:
        with Pool(4) as pool:
            for bracket,g,c in pool.imap(task,((b,j) for j in range(300,600) for b in ('B3','B4')),chunksize=2):
                files[bracket].write(json.dumps(g)+'\n')
                diag[bracket].write(json.dumps(dict(seed=g['seed'],events=c,outcome=g['outcome']))+'\n')
                counts[(bracket,g['outcome'])]+=1
                if sum(counts.values())%100==0:
                    print(dict(counts),flush=True)
    finally:
        for f in list(files.values())+list(diag.values()):f.close()
    print(dict(counts),flush=True)
