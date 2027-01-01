"""Extend both B4 Sol Ring land swaps and the shared V4 baseline to 1,000."""
import argparse
import gzip
import hashlib
import json
from pathlib import Path
from concurrent.futures import ProcessPoolExecutor
from .audit import HERE, ROOT
from .run_confirmed_v4_b4 import main_deck
from .run_confirmed_v3_b4 import batch
from .run_fixed_baseline import report
from .render_fixed_baseline import render
from .run_sequential_v3 import paired
from .pool_review import legal_deck

SEED=34000000
N=1000


def read_games(path):
    with gzip.open(path,'rt') as f:
        return list(map(json.loads,f))


def main():
    p=argparse.ArgumentParser()
    p.add_argument('--execute',action='store_true')
    p.add_argument('--out',type=Path,default=HERE/'results/v4-b4-sol-ring-land-n1000')
    a=p.parse_args()
    base=main_deck()
    cuts={'baseline':None,'triome':'Raugrin Triome','three-tree':'Three Tree City'}
    decks={k:[('Sol Ring' if c==cut else c) for c in base] for k,cut in cuts.items()}
    assert all(legal_deck(d) for d in decks.values())
    if not a.execute:
        print('Extend 3 arms from 300 to 1000; 2100 new games')
        return
    from tools.pool_readiness import check_pool
    for deck in decks.values():
        gate=check_pool(ROOT,deck+['Gandalf, Party Guest'],[
            'projects/gandalf/pilot_validation.json','projects/gandalf/pool_validation.json',
            'projects/gandalf/fixed_baseline_validation.json','projects/gandalf/confirmed_v3/validation.json',
            'projects/gandalf/confirmed_v4/validation.json'])
        if not gate['ready']:
            raise RuntimeError(str(gate))
    sources={'baseline':HERE/'results/v4-b4-sol-ring-n300/baseline.jsonl.gz',
             'triome':HERE/'results/v4-b4-sol-ring-n300/sol-ring.jsonl.gz',
             'three-tree':HERE/'results/v4-b4-three-tree-sol-ring-n300/games.jsonl.gz'}
    old={k:read_games(v) for k,v in sources.items()}
    for rows in old.values():
        assert [r['seed'] for r in rows]==list(range(SEED,SEED+300))
        assert [r['seat'] for r in rows]==[i%4 for i in range(300)]
    a.out.mkdir(parents=True,exist_ok=False)
    manifest=dict(bracket='B4',version='confirmed_v4',games_per_arm=N,new_games=2100,
        seed_start=SEED,seat='i % 4',cuts=cuts,incoming='Sol Ring',main=decks,
        prior_sources={k:dict(path=str(v.relative_to(HERE)),sha256=hashlib.sha256(v.read_bytes()).hexdigest())
                       for k,v in sources.items()},
        pilot='ConfirmedV3B4 / AlphaPilot',opponents='Lab b4.High')
    (a.out/'run.json').write_text(json.dumps(manifest,indent=2)+'\n')
    all_rows={}
    with ProcessPoolExecutor(max_workers=6) as pool:
        for label,deck in decks.items():
            jobs=[(i,min(i+25,N),SEED,deck) for i in range(300,N,25)]
            rows=old[label]+[r for block in pool.map(batch,jobs) for r in block]
            assert len(rows)==N and [r['seed'] for r in rows]==list(range(SEED,SEED+N))
            all_rows[label]=rows
            with gzip.open(a.out/(label+'.jsonl.gz'),'wt') as f:
                for r in rows:
                    f.write(json.dumps(r,separators=(',',':'))+'\n')
            arm=a.out/label
            arm.mkdir()
            report(arm,rows,deck)
            render(arm)
            for name in ('summary.json','selection.json'):
                file=arm/name
                s=json.loads(file.read_text())
                s['bracket']='B4'
                s.pop('swaps',None)
                file.write_text(json.dumps(s,indent=2)+'\n')
            (arm/'run.json').write_text(json.dumps(dict(bracket='B4',label=label,games=N,
                seed_start=SEED,main=deck,source='../run.json'),indent=2)+'\n')
            f=arm/'report.html'
            f.write_text(f.read_text().replace('Gandalf B3',f'Gandalf B4 · {label}'))
            print(label,len(rows),flush=True)
    result=dict(bracket='B4',n=N,new_games=2100,comparisons={
        k:paired(all_rows['baseline'],all_rows[k]) for k in ('triome','three-tree')},
        outcomes={k:json.loads((a.out/k/'summary.json').read_text())['outcomes'] for k in decks},
        status='Exploratory; locked V4 unchanged')
    (a.out/'comparison.json').write_text(json.dumps(result,indent=2)+'\n')
    print(json.dumps(result),flush=True)


if __name__=='__main__':
    main()
