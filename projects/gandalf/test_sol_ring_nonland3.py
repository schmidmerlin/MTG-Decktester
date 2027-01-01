"""B4 N300 independent Sol Ring swaps against the three weakest nonlands."""
import argparse
import csv
import gzip
import hashlib
import json
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
from .audit import HERE, ROOT
from .run_confirmed_v4_b4 import main_deck
from .run_confirmed_v3_b4 import batch
from .run_fixed_baseline import report
from .render_fixed_baseline import render
from .run_sequential_v3 import paired
from .pool_review import legal_deck

N=300
SEED=35000000
CUTS=['Gogo, Master of Mimicry','Flame of Anor','Hermes, Overseer of Elpis']


def main():
    p=argparse.ArgumentParser()
    p.add_argument('--execute',action='store_true')
    p.add_argument('--out',type=Path,default=HERE/'results/v4-b4-sol-ring-nonland3-n300')
    a=p.parse_args()
    base=main_deck()
    with (HERE/'results/v4-b4-sol-ring-land-n1000/baseline/cards.csv').open() as f:
        stats=list(csv.DictReader(f))
    ranked=sorted((r for r in stats if r['origin']=='Main' and 'Land' not in r['category']
                   and int(r['drawn_n'])>=100),key=lambda r:(float(r['drawn_wr']),r['card']))
    assert [r['card'] for r in ranked[:3]]==CUTS
    decks={'baseline':base}
    for i,cut in enumerate(CUTS,1):
        assert base.count(cut)==1 and 'Sol Ring' not in base
        decks['swap-'+str(i)]=['Sol Ring' if c==cut else c for c in base]
    assert all(legal_deck(d) for d in decks.values())
    if not a.execute:
        print(json.dumps(dict(bracket='B4',n=N,cuts=CUTS,total_games=4*N),indent=2))
        return
    from tools.pool_readiness import check_pool
    for d in decks.values():
        gate=check_pool(ROOT,d+['Gandalf, Party Guest'],[
            'projects/gandalf/pilot_validation.json','projects/gandalf/pool_validation.json',
            'projects/gandalf/fixed_baseline_validation.json','projects/gandalf/confirmed_v3/validation.json',
            'projects/gandalf/confirmed_v4/validation.json'])
        if not gate['ready']:
            raise RuntimeError(str(gate))
    a.out.mkdir(parents=True,exist_ok=False)
    manifest=dict(bracket='B4',n=N,seed_start=SEED,seat='i % 4',total_games=4*N,
        selection='Lowest Drawn WR among main nonlands, N>=100, no protection, V4 B4 land-test baseline N1000',
        cuts=CUTS,incoming='Sol Ring',decks=decks,pilot='ConfirmedV3B4 / AlphaPilot',opponents='Lab b4.High',
        source_sha256=hashlib.sha256((HERE/'results/v4-b4-sol-ring-land-n1000/baseline/cards.csv').read_bytes()).hexdigest())
    (a.out/'run.json').write_text(json.dumps(manifest,indent=2)+'\n')
    arms={}
    with ProcessPoolExecutor(max_workers=6) as pool:
        for label,d in decks.items():
            jobs=[(i,min(i+20,N),SEED,d) for i in range(0,N,20)]
            rows=[r for block in pool.map(batch,jobs) for r in block]
            assert len(rows)==N
            arms[label]=rows
            with gzip.open(a.out/(label+'.jsonl.gz'),'wt') as f:
                for r in rows:
                    f.write(json.dumps(r,separators=(',',':'))+'\n')
            arm=a.out/label
            arm.mkdir()
            report(arm,rows,d)
            render(arm)
            for name in ('summary.json','selection.json'):
                f=arm/name
                s=json.loads(f.read_text())
                s['bracket']='B4'
                s.pop('swaps',None)
                f.write_text(json.dumps(s,indent=2)+'\n')
            (arm/'run.json').write_text(json.dumps(dict(bracket='B4',label=label,games=N,
                seed_start=SEED,main=d),indent=2)+'\n')
            f=arm/'report.html'
            f.write_text(f.read_text().replace('Gandalf B3',f'Gandalf B4 · {label}')
                .replace('N1000','N300').replace('1,000 games','300 games'))
            print(label,N,flush=True)
    comparison=dict(bracket='B4',n=N,total_games=4*N,cuts=CUTS,
        outcomes={k:dict(Counter(r['outcome'] for r in v)) for k,v in arms.items()},
        paired={k:paired(arms['baseline'],arms[k]) for k in arms if k!='baseline'},
        status='Exploratory; locked V4 unchanged')
    (a.out/'comparison.json').write_text(json.dumps(comparison,indent=2)+'\n')
    print(json.dumps(comparison),flush=True)


if __name__=='__main__':
    main()
