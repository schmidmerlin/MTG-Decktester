"""Behaviour audit, not a swap-strength comparison."""
import argparse
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
import json
from pathlib import Path
import signal
import traceback
from .behaviour_windows import WindowPilot, BLASTS, EXTRA, WATCH
from .sideboard_rules import SideboardB4
from .sideboard_preflight import check_selected_pool, load_pool
from .review_adapter import submitted
from .playable_adapter import b4, run_table

SEED=5400000000

def play(job):
    label, i, instrumented=job
    signal.signal(signal.SIGALRM, lambda *_: (_ for _ in ()).throw(TimeoutError('15s')))
    signal.alarm(15)
    try:
        config=json.loads(Path('projects/zurgo/experiments/b4-36-sequential/list.json').read_text())
        deck=config['maindeck']
        if label != 'Reference':
            assert label not in deck
            deck=[label if x=='Dolmen Gate' else x for x in deck]
        data,zones=submitted()
        data.update(load_pool()[3])
        cfg=b4.High.default_config();cfg.limit=30
        seed=SEED+i
        pod=[b4.plan(seed,j)['kind'] for j in range(3)]
        cls=WindowPilot if instrumented else SideboardB4
        t=cls(['pilot',*pod],seed,cfg)
        t.setup();t.prepare_sideboard(data,zones['Commander']+deck)
        result=run_table(t,'B4',i%4,30,fixture='behaviour-window-audit')
        if not instrumented:
            return dict(outcome=result['outcome'],events=result['events'])
        return dict(label=label,index=i,outcome=result['outcome'],
            counts={n+'|'+e:v for (n,e),v in t.observations.items()},
            examples=t.examples,events=result['events'] if i<3 else None)
    except TimeoutError:
        return dict(label=label,index=i,outcome='technical_limit')
    except Exception:
        return dict(label=label,index=i,outcome='error',reason=traceback.format_exc()[-2500:])
    finally:
        signal.alarm(0)

def main():
    p=argparse.ArgumentParser()
    p.add_argument('--out',required=True,type=Path)
    p.add_argument('--workers',type=int,default=8)
    a=p.parse_args()
    pre=check_selected_pool()
    if not pre['ready']:raise RuntimeError(pre)
    a.out.mkdir(parents=True,exist_ok=False)
    # Existing main-deck cards use the unchanged reference. Each extra is
    # inserted separately to make its behaviour observable, not to rank swaps.
    labels=['Reference',*BLASTS,*EXTRA]
    outcomes={l:Counter() for l in labels}
    totals={l:Counter() for l in labels}
    games={l:Counter() for l in labels}
    examples={l:{} for l in labels}
    with ProcessPoolExecutor(max_workers=a.workers) as ex:
        for i in range(3):
            normal=play(('Reference',i,False))
            observed=play(('Reference',i,True))
            if normal.get('events')!=observed.get('events') or normal.get('outcome')!=observed.get('outcome'):
                raise RuntimeError('Observer changed the reference path')
        with (a.out/'games.jsonl').open('x') as f:
            for r in ex.map(play,((l,i,True) for l in labels for i in range(300)),chunksize=5):
                l=r['label'];r.pop('events',None)
                f.write(json.dumps(r,ensure_ascii=False)+'\n')
                outcomes[l][r['outcome']]+=1
                if r['outcome'] not in ('win','loss','draw'):continue
                totals[l].update(r['counts'])
                games[l].update(r['counts'].keys())
                for k,v in r['examples'].items():
                    examples[l].setdefault(k,dict(index=r['index'],**v))
    result=dict(seed=SEED,attempts_per_configuration=300,bracket='B4',
        reference='b4-36-sequential',injected_cut='Dolmen Gate',
        observer_equivalence='3 reference games: identical events and outcomes',
        outcomes=outcomes,events=totals,event_games=games,examples=examples)
    (a.out/'summary.json').write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n')
    print(json.dumps(outcomes),flush=True)
    if any(x.get('error',0) for x in outcomes.values()):raise RuntimeError('Audit errors')

if __name__=='__main__':main()
