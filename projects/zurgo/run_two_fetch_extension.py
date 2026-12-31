"""Add 300 paired attempts to two explicitly selected Zurgo land swaps."""
import argparse
from concurrent.futures import ProcessPoolExecutor, as_completed
import hashlib
import json
from pathlib import Path
import time

from . import run_land_shortlist as base
from . import run_fetch_extension as prior
from .run_b4_individual_grid import sha, sources

ROOT=Path(__file__).resolve().parents[2]
PRIOR=ROOT/'projects/zurgo/results/2026-12-31-b4-fetch-extension'
SEED=6900000000
N=300
CAP=900
PAIRS=[('Scalding Tarn','Mountain'),('Windswept Heath','Mana Confluence')]


def build():
    arms,old=prior.build()
    lookup={(a['incoming'],a['outgoing']):a for a in arms[1:]}
    selected=[arms[0]]+[dict(lookup[p],id=f'pair-{i:02d}') for i,p in enumerate(PAIRS,1)]
    manifest=json.loads((PRIOR/'plan.json').read_text())
    assert sha(selected[0]['deck'])==manifest['reference_hash']
    assert len(selected)*N==CAP
    return selected


def init():
    base.SEED=SEED
    base.init()


def execute(arm,folder):
    base.SEED=SEED
    return base.execute_arm(arm,folder)


def main():
    p=argparse.ArgumentParser()
    p.add_argument('--out',type=Path,required=True)
    p.add_argument('--plan-only',action='store_true')
    a=p.parse_args()
    arms=build()
    check=base.engine.check_selected_pool()
    if not check['ready']:raise SystemExit(str(check))
    a.out.mkdir(parents=True,exist_ok=True)
    plan=dict(n_new=N,seed=SEED,max_new_games=CAP,reference_reused=True,
        reference_hash=sha(arms[0]['deck']),sources=sources(),
        prior_plan_sha256=hashlib.sha256((PRIOR/'plan.json').read_bytes()).hexdigest(),
        arms=[{k:v for k,v in x.items() if k!='deck'}|{'deck_hash':sha(x['deck'])} for x in arms],
        metric_schema='fetch-source-inclusive-v2',note='Only the two requested swaps. No retries.')
    pth=a.out/'plan.json'
    if pth.exists():
        if json.loads(pth.read_text())!=plan:raise SystemExit('Plan changed')
    else:pth.write_text(json.dumps(plan,ensure_ascii=False,indent=2)+'\n')
    if a.plan_only:
        print('Plan: 2 x 300 plus 300 shared reference = 900 attempts')
        return
    folder=a.out/'games';folder.mkdir(exist_ok=True)
    if any(folder.iterdir()):raise SystemExit('Existing games; no automatic reruns.')
    start=time.monotonic();init()
    print('Reference',execute(arms[0],folder),flush=True)
    results={}
    with ProcessPoolExecutor(max_workers=2,initializer=init) as pool:
        for f in as_completed([pool.submit(execute,x,folder) for x in arms[1:]]):
            k,v=f.result();results[k]=v;print(k,v,flush=True)
    (a.out/'complete.json').write_text(json.dumps(dict(attempts=CAP,
        elapsed_seconds=time.monotonic()-start,outcomes=results),indent=2)+'\n')


if __name__=='__main__':main()
