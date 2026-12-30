"""Compare the confirmed two-swap Zurgo build with the B4 reference."""
import argparse
from concurrent.futures import ProcessPoolExecutor
import json
from pathlib import Path
from .run_b4_individual_grid import play, sha, sources
from .sideboard_preflight import check_selected_pool

SEED=5800000000
N=1000
VALID={'win','loss','draw'}

def main():
    p=argparse.ArgumentParser()
    p.add_argument('--out',type=Path,required=True)
    p.add_argument('--workers',type=int,default=8)
    a=p.parse_args()
    check=check_selected_pool()
    if not check['ready']:raise SystemExit(str(check))
    root=Path(__file__).resolve().parents[2]
    cfg=json.loads((root/'projects/zurgo/experiments/b4-36-retest-pool/list.json').read_text())
    deck=cfg['maindeck']
    swaps={'Mayhem Devil':'Blade Historian','Yawgmoth, Thran Physician':'Talisman of Conviction'}
    assert all(deck.count(c)==1 and n not in deck for c,n in swaps.items())
    combined=[swaps.get(c,c) for c in deck]
    assert len(deck)==len(combined)==99
    variants={'reference':dict(maindeck=deck),'combined':dict(maindeck=combined)}
    manifest=dict(bracket='B4',target_valid_pairs=N,seed=SEED,seats='i % 4',
        sources=sources(),preflight=check,variants=variants,swaps=swaps,
        hashes={k:sha(v['maindeck']) for k,v in variants.items()},board_limit=300,timeout_seconds=15)
    a.out.mkdir(parents=True,exist_ok=True)
    mf=a.out/'run.json'
    if mf.exists() and json.loads(mf.read_text())!=manifest:raise SystemExit('Manifest changed')
    if not mf.exists():mf.write_text(json.dumps(manifest,indent=2)+'\n')
    logpath=a.out/'games.jsonl'
    rows={}
    if logpath.exists():
        for line in logpath.open():
            r=json.loads(line);rows[r['variant'],r['seed']]=r
    with ProcessPoolExecutor(max_workers=a.workers) as ex, logpath.open('a') as log:
        for start in range(0,3000,25):
            def valid_count():
                return sum(all(rows.get((k,SEED+i),{}).get('outcome') in VALID for k in variants)
                    for i in range(start))
            if valid_count()>=N:break
            seeds=[(SEED+i,i%4) for i in range(start,start+25)]
            jobs=[(k,v,[s for s in seeds if (k,s[0]) not in rows]) for k,v in variants.items()]
            jobs=[j for j in jobs if j[2]]
            for (k,_,_),results in zip(jobs,ex.map(play,[j[1] for j in jobs],[j[2] for j in jobs])):
                for r in results:
                    r['variant']=k;rows[k,r['seed']]=r
                    log.write(json.dumps(r,ensure_ascii=False)+'\n')
                    if r['outcome']=='error':
                        log.flush();raise RuntimeError(r.get('error'))
            log.flush()
            print('attempted pairs',start+25,flush=True)
        else:raise RuntimeError('Seed budget exhausted')
    (a.out/'complete.json').write_text(json.dumps(dict(target=N,status='complete'))+'\n')
if __name__=='__main__':main()
