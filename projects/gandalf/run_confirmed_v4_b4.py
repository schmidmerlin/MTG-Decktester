"""Fixed V4 Gandalf baseline versus B4, 1,000 games."""
import argparse
import csv
import gzip
import hashlib
import json
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

from .audit import HERE, ROOT
from .run_confirmed_v3_b4 import batch
from .run_confirmed_v3 import main_deck as v3_deck, SEED
from .run_fixed_baseline import report
from .render_fixed_baseline import render
from .pool_review import legal_deck


def main_deck():
    folder=HERE/'confirmed_v4'
    manifest=json.loads((folder/'manifest.json').read_text())
    text=(folder/'deck.txt').read_text()
    assert hashlib.sha256(text.encode()).hexdigest()==manifest['deck_sha256']
    swaps=manifest['confirmed_swaps']
    deck=[swaps.get(c,c) for c in v3_deck()]
    listed=[line[2:] for line in text.splitlines() if line.startswith('1 ') and line!='1 Gandalf, Party Guest']
    assert deck==listed and legal_deck(deck)
    return deck


def main():
    p=argparse.ArgumentParser()
    p.add_argument('--execute',action='store_true')
    p.add_argument('--out',type=Path,default=HERE/'results/confirmed-v4-b4-n1000')
    p.add_argument('--workers',type=int,default=6)
    a=p.parse_args()
    deck=main_deck()
    if not a.execute:
        print('V4 B4 N1000, no swaps, seed',SEED)
        return
    from tools.pool_readiness import check_pool
    gate=check_pool(ROOT,deck+['Gandalf, Party Guest'],[
        'projects/gandalf/pilot_validation.json','projects/gandalf/pool_validation.json',
        'projects/gandalf/fixed_baseline_validation.json','projects/gandalf/confirmed_v3/validation.json',
        'projects/gandalf/confirmed_v4/validation.json'])
    if not gate['ready']:
        raise RuntimeError(str(gate))
    a.out.mkdir(parents=True,exist_ok=False)
    files=[HERE/'run_confirmed_v4_b4.py',HERE/'run_confirmed_v3_b4.py',HERE/'run_fixed_b4.py',
           HERE/'alpha_pilot.py',HERE/'confirmed_v4/deck.txt',HERE/'confirmed_v4/validation.json']
    manifest=dict(bracket='B4',version='confirmed_v4',games=1000,seed_start=SEED,
        seat='i % 4',pilot='ConfirmedV3B4 (AlphaPilot with B4 opponent routing)',
        opponents='Lab b4.High',main=deck,swaps_during_test=False,
        source_sha256={str(f.relative_to(HERE)):hashlib.sha256(f.read_bytes()).hexdigest() for f in files},
        lab_sha256={f.name:hashlib.sha256(f.read_bytes()).hexdigest()
                    for f in (ROOT/'baseline_v06/Lab').glob('*.py')})
    (a.out/'run.json').write_text(json.dumps(manifest,indent=2)+'\n')
    jobs=[(i,min(i+25,1000),SEED,deck) for i in range(0,1000,25)]
    rows=[]
    with ProcessPoolExecutor(max_workers=min(8,max(1,a.workers))) as pool:
        for result in pool.map(batch,jobs):
            rows.extend(result)
            print(f'{len(rows)}/1000',flush=True)
    with gzip.open(a.out/'games.jsonl.gz','wt') as f:
        for r in rows:
            f.write(json.dumps(r,separators=(',',':'))+'\n')
    report(a.out,rows,deck)
    render(a.out)
    for name in ('summary.json','selection.json'):
        f=a.out/name
        s=json.loads(f.read_text())
        s['bracket']='B4'
        if name=='summary.json':
            s['version']='confirmed_v4'
            s.pop('swaps',None)
        f.write_text(json.dumps(s,indent=2)+'\n')
    f=a.out/'report.html'
    f.write_text(f.read_text().replace('Gandalf B3','Gandalf V4 · B4'))
    print((a.out/'summary.json').read_text()[:200],flush=True)


if __name__=='__main__':
    main()
