"""Matched B4 test of Raugrin Triome -> Sol Ring against locked V4."""
import argparse
import gzip
import json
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
CUT='Raugrin Triome'
IN='Sol Ring'


def main():
    p=argparse.ArgumentParser()
    p.add_argument('--execute',action='store_true')
    p.add_argument('--out',default=str(HERE/'results/v4-b4-sol-ring-n300'))
    a=p.parse_args()
    base=main_deck()
    assert base.count(CUT)==1 and IN not in base
    trial=[IN if c==CUT else c for c in base]
    assert legal_deck(trial)
    if not a.execute:
        print('B4 matched N300 per arm',CUT,'->',IN)
        return
    from tools.pool_readiness import check_pool
    gate=check_pool(ROOT,trial+['Gandalf, Party Guest'],[
        'projects/gandalf/pilot_validation.json','projects/gandalf/pool_validation.json',
        'projects/gandalf/fixed_baseline_validation.json','projects/gandalf/confirmed_v3/validation.json',
        'projects/gandalf/confirmed_v4/validation.json'])
    if not gate['ready']:
        raise RuntimeError(str(gate))
    from pathlib import Path
    out=Path(a.out)
    out.mkdir(parents=True,exist_ok=False)
    results=[]
    with ProcessPoolExecutor(max_workers=6) as pool:
        for label,deck in [('baseline',base),('sol-ring',trial)]:
            jobs=[(i,min(i+20,N),SEED,deck) for i in range(0,N,20)]
            rows=[r for block in pool.map(batch,jobs) for r in block]
            with gzip.open(out/(label+'.jsonl.gz'),'wt') as f:
                for r in rows:
                    f.write(json.dumps(r,separators=(',',':'))+'\n')
            arm=out/label
            arm.mkdir()
            report(arm,rows,deck)
            render(arm)
            for name in ('summary.json','selection.json'):
                path=arm/name
                s=json.loads(path.read_text())
                s['bracket']='B4'
                if name=='summary.json':
                    s.pop('swaps',None)
                path.write_text(json.dumps(s,indent=2)+'\n')
            f=arm/'report.html'
            f.write_text(f.read_text().replace('Gandalf B3',f'Gandalf B4 · {label}').replace('N1000','N300').replace('1,000 games','300 games'))
            results.append(rows)
            print(label,len(rows),flush=True)
    comp=dict(bracket='B4',n=N,seed=SEED,cut=CUT,incoming=IN,
              comparison=paired(*results),outcomes={k:dict(__import__('collections').Counter(r['outcome'] for r in rows))
              for k,rows in zip(('baseline','sol-ring'),results)},
              selection='Lowest Drawn WR among V4 B4 land cards, including modal lands; N>=100.',
              status='Exploratory; locked V4 unchanged')
    (out/'comparison.json').write_text(json.dumps(comp,indent=2)+'\n')
    print(json.dumps(comp['comparison']),flush=True)


if __name__=='__main__':
    main()
