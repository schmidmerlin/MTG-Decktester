"""Test Sol Ring for Three Tree City against the existing V4 B4 N300 baseline."""
import argparse
import gzip
import json
import hashlib
from pathlib import Path
from concurrent.futures import ProcessPoolExecutor
from .audit import HERE, ROOT
from .run_confirmed_v4_b4 import main_deck
from .run_confirmed_v3_b4 import batch
from .run_fixed_baseline import report
from .render_fixed_baseline import render
from .pool_review import legal_deck
from .run_sequential_v3 import paired

N=300
SEED=34000000
CUT='Three Tree City'
IN='Sol Ring'


def main():
    p=argparse.ArgumentParser()
    p.add_argument('--execute',action='store_true')
    p.add_argument('--out',type=Path,default=HERE/'results/v4-b4-three-tree-sol-ring-n300')
    a=p.parse_args()
    base=main_deck()
    assert base.count(CUT)==1 and IN not in base
    deck=[IN if c==CUT else c for c in base]
    assert legal_deck(deck)
    if not a.execute:
        print('B4 N300:',CUT,'->',IN)
        return
    from tools.pool_readiness import check_pool
    gate=check_pool(ROOT,deck+['Gandalf, Party Guest'],[
        'projects/gandalf/pilot_validation.json','projects/gandalf/pool_validation.json',
        'projects/gandalf/fixed_baseline_validation.json','projects/gandalf/confirmed_v3/validation.json',
        'projects/gandalf/confirmed_v4/validation.json'])
    if not gate['ready']:
        raise RuntimeError(str(gate))
    source=HERE/'results/v4-b4-sol-ring-n300/baseline.jsonl.gz'
    with gzip.open(source,'rt') as f:
        baseline=list(map(json.loads,f))
    assert len(baseline)==N and [r['seed'] for r in baseline]==list(range(SEED,SEED+N))
    a.out.mkdir(parents=True,exist_ok=False)
    jobs=[(i,min(i+20,N),SEED,deck) for i in range(0,N,20)]
    with ProcessPoolExecutor(max_workers=6) as pool:
        rows=[r for block in pool.map(batch,jobs) for r in block]
    with gzip.open(a.out/'games.jsonl.gz','wt') as f:
        for r in rows:
            f.write(json.dumps(r,separators=(',',':'))+'\n')
    report(a.out,rows,deck)
    render(a.out)
    from collections import Counter
    result=dict(bracket='B4',n=N,seed=SEED,cut=CUT,incoming=IN,comparison=paired(baseline,rows),
        outcomes=dict(Counter(r['outcome'] for r in rows)),
        baseline_source=str(source.relative_to(HERE)),
        baseline_sha256=hashlib.sha256(source.read_bytes()).hexdigest(),
        main=deck,status='Exploratory; locked V4 unchanged')
    (a.out/'comparison.json').write_text(json.dumps(result,indent=2)+'\n')
    for name in ('summary.json','selection.json'):
        f=a.out/name
        data=json.loads(f.read_text())
        data['bracket']='B4'
        data.pop('swaps',None)
        f.write_text(json.dumps(data,indent=2)+'\n')
    (a.out/'run.json').write_text(json.dumps(dict(bracket='B4',games=N,seed_start=SEED,
        pilot='ConfirmedV3B4 / AlphaPilot',cut=CUT,incoming=IN,main=deck,
        baseline_source=result['baseline_source'],baseline_sha256=result['baseline_sha256']),indent=2)+'\n')
    f=a.out/'report.html'
    f.write_text(f.read_text().replace('Gandalf B3','Gandalf B4 · Sol Ring').replace('N1000','N300')
        .replace('1,000 games','300 games').replace('<p><a href="cards.csv">','<p><a href="comparison.json">Paired comparison</a> · <a href="cards.csv">'))
    print(json.dumps(result['comparison']),flush=True)


if __name__=='__main__':
    main()
