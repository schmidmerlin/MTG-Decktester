"""Paired B4 one-card comparisons against Dolmen Gate."""
import argparse
from concurrent.futures import ProcessPoolExecutor
from collections import Counter
import csv
import hashlib
import json
from pathlib import Path
import signal
import traceback
from .run_sideboard import game, BoardComplexityLimit
from .run_b3_presence import summarize
from .sideboard_preflight import check_selected_pool, load_pool
from .review_adapter import submitted

CANDIDATES = ['Pyroblast', 'Red Elemental Blast', 'Blade Historian',
              'Ophiomancer', "Dawn's Truce", 'Redirect Lightning']
CUT = 'Dolmen Gate'
SEED = 5300000000

def digest(value):
    return hashlib.sha256(json.dumps(value, ensure_ascii=False).encode()).hexdigest()

def timeout(*args):
    raise TimeoutError('game time budget')

def chunk(job):
    label, deck, indices = job
    signal.signal(signal.SIGALRM, timeout)
    rows = []
    for i in indices:
        try:
            signal.setitimer(signal.ITIMER_REAL, 15)
            v = {'maindeck': deck}
            result = summarize(game('B4', SEED+i, i%4, v, board_limit=300))
        except (TimeoutError, BoardComplexityLimit) as e:
            result = dict(outcome='technical_limit', reason=str(e))
        except Exception:
            result = dict(outcome='error', reason=traceback.format_exc()[-2500:])
        finally:
            signal.setitimer(signal.ITIMER_REAL, 0)
        rows.append(dict(index=i, **result))
    return label, rows

def main():
    p=argparse.ArgumentParser()
    p.add_argument('--out', required=True, type=Path)
    p.add_argument('--workers', type=int, default=6)
    a=p.parse_args()
    pre=check_selected_pool()
    if not pre['ready']: raise RuntimeError(pre)
    zones, board, _, extra=load_pool()
    config=json.loads(Path('projects/zurgo/experiments/b4-36-sequential/list.json').read_text())
    base=config['maindeck']
    assert CUT in base and set(CANDIDATES)<=set(board) and not set(CANDIDATES)&set(base)
    main_data,_=submitted()
    data={**main_data, **extra}
    decks={'Reference':base}
    decks.update({n:[n if x==CUT else x for x in base] for n in CANDIDATES})
    a.out.mkdir(parents=True,exist_ok=False)
    manifest=dict(bracket='B4',reference='b4-36-sequential',cut=CUT,
        candidates=CANDIDATES,attempts=300,seed=SEED,seats='index modulo 4',
        deck_hashes={n:digest(d) for n,d in decks.items()},
        sources={str(q):hashlib.sha256(q.read_bytes()).hexdigest() for q in sorted(
            list(Path('projects/zurgo').glob('*.py')) +
            [Path('projects/zurgo/sideboard_cards.json'),Path('projects/zurgo/cards.json'),
             Path('projects/zurgo/pilot_validation.json'),
             Path('projects/zurgo/experiments/b4-36-sequential/list.json'),
             *Path('baseline_v06/Lab').glob('*.py')])})
    (a.out/'run.json').write_text(json.dumps(manifest,indent=2)+'\n')
    jobs=[(n,d,list(range(i,min(i+25,300)))) for n,d in decks.items() for i in range(0,300,25)]
    rows={n:{} for n in decks}
    with ProcessPoolExecutor(max_workers=a.workers) as ex, (a.out/'games.jsonl').open('x') as f:
        for n, block in ex.map(chunk,jobs):
            for r in block:
                rows[n][r['index']]=r
                f.write(json.dumps(dict(variant=n,**r),ensure_ascii=False)+'\n')
            f.flush()
    valid={'win','loss','draw'}
    errors=sum(r['outcome']=='error' for rs in rows.values() for r in rs.values())
    outcomes={n:dict(Counter(r['outcome'] for r in rs.values())) for n,rs in rows.items()}
    comparisons={}
    for n in CANDIDATES:
        pairs=[(rows['Reference'][i],rows[n][i]) for i in range(300)
               if rows['Reference'][i]['outcome'] in valid and rows[n][i]['outcome'] in valid]
        diffs=[int(b['outcome']=='win')-int(a['outcome']=='win') for a,b in pairs]
        size=len(diffs)
        mean=sum(diffs)/size if size else 0
        se=(sum((x-mean)**2 for x in diffs)/(size-1)/size)**.5 if size>1 else 0
        comparisons[n]=dict(n=size,reference_wins=sum(a['outcome']=='win' for a,b in pairs),
            wins=sum(b['outcome']=='win' for a,b in pairs),delta_pp=100*mean,
            ci95_pp=[100*(mean-1.96*se),100*(mean+1.96*se)],
            gains=diffs.count(1),losses=diffs.count(-1))
    # Aggregate all valid observations where the card is in that variant.
    metrics={}
    for n,deck in decks.items():
        for card in set(deck):
            m=metrics.setdefault(card,{k:Counter() for k in ('overall','drawn','played','t4')})
            for r in rows[n].values():
                if r['outcome'] not in valid: continue
                win=r['outcome']=='win'
                for k in m:
                    if k=='overall' or card in r.get(k,[]):
                        m[k]['n']+=1
                        m[k]['wins']+=win
    result=dict(outcomes=outcomes,comparisons=comparisons,errors=errors,
        metrics={c:{k:dict(v) for k,v in m.items()} for c,m in metrics.items()})
    (a.out/'summary.json').write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n')
    print(json.dumps(dict(outcomes=outcomes,comparisons=comparisons,errors=errors),indent=2),flush=True)
    if errors: raise RuntimeError('Technical errors require review')

if __name__=='__main__': main()
