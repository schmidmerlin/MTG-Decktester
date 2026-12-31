"""Single-slot B4 GC comparisons with one shared paired reference."""
import argparse
from collections import Counter
from concurrent.futures import ProcessPoolExecutor, as_completed
import gzip
import json
from pathlib import Path
import signal
import time
import traceback

from . import run_gc_explore as gc
from .run_b4_individual_grid import sha, sources
from tools.pool_readiness import check_pool

ROOT = Path(__file__).resolve().parents[2]
BASE = ROOT/'projects/zurgo/experiments/b4-36-land-revert/list.json'
IN = ["Orcish Bowmasters", "Vampiric Tutor", "Jeska's Will"]
OUT = ['Dire Tactics', 'Untimely Malfunction', 'Karlach, Fury of Avernus',
       'Firebender Ascension', "Teferi's Protection"]
SEED = 7200000000
N = 300


def build():
    cfg = json.loads(BASE.read_text())
    deck = cfg['maindeck']
    assert len(deck) == 99 and cfg['lands'] == 36 and sha(deck) == cfg['deck_sha256']
    assert len(set(OUT)) == 5 and all(deck.count(n) == 1 for n in OUT)
    assert not set(IN) & set(deck)
    arms = [dict(id='reference', incoming='', outgoing='', deck=deck)]
    for incoming in IN:
        for outgoing in OUT:
            d = deck.copy()
            d[d.index(outgoing)] = incoming
            arms.append(dict(id=f'pair-{len(arms):02}', incoming=incoming,
                             outgoing=outgoing, deck=d))
    assert len(arms)*N == 4800
    return arms


def execute(arm, folder):
    dest = folder/(arm['id']+'.jsonl.gz')
    counts = Counter()
    with gzip.open(dest, 'xt', encoding='utf8') as f:
        for i in range(N):
            seed = SEED+i
            try:
                signal.setitimer(signal.ITIMER_REAL, 15)
                row = gc.play(arm['deck'], seed, i%4)
            except TimeoutError as exc:
                row = dict(outcome='technical_limit', reason=str(exc))
            except Exception:
                row = dict(outcome='error', reason=traceback.format_exc())
            finally:
                signal.setitimer(signal.ITIMER_REAL, 0)
            counts[row['outcome']] += 1
            f.write(json.dumps(dict(index=i,seed=seed,seat=i%4,**row))+'\n')
    return arm['id'], dict(counts)


def main():
    p = argparse.ArgumentParser()
    p.add_argument('--out', type=Path, required=True)
    p.add_argument('--workers', type=int, default=6)
    p.add_argument('--plan-only', action='store_true')
    a = p.parse_args()
    arms = build()
    pre = check_pool(ROOT, IN, ['projects/zurgo/pilot_validation.json'])
    if not pre['ready']:
        raise SystemExit(str(pre))
    # Resolve all cards in the same data set used by the pilot.
    gc.init()
    for arm in arms:
        assert all(n in gc.engine.DATA for n in arm['deck'])
    manifest = dict(bracket='B4',seed=SEED,n=N,max_games=4800,
        reference_hash=sha(arms[0]['deck']),sources=sources(),
        selection='Four weak nonland slots selected using previous GC and combined B4 metrics; '
                  'Teferi protection is the incumbent GC. All 3 x 5 individual swaps.',
        arms=[{k:v for k,v in x.items() if k!='deck'}|{'deck_hash':sha(x['deck'])} for x in arms])
    a.out.mkdir(parents=True,exist_ok=True)
    path = a.out/'plan.json'
    if path.exists() and json.loads(path.read_text()) != manifest:
        raise SystemExit('Plan changed')
    path.write_text(json.dumps(manifest,indent=2,ensure_ascii=False)+'\n')
    if a.plan_only:
        print('Preflight passed; 4,800 maximum attempts, no games started.')
        return
    folder = a.out/'games'
    folder.mkdir(exist_ok=True)
    if any(folder.iterdir()):
        raise SystemExit('Existing results; no automatic retries.')
    start = time.monotonic()
    outcomes = Counter()
    with ProcessPoolExecutor(max_workers=a.workers,initializer=gc.init) as ex:
        futures = [ex.submit(execute,arm,folder) for arm in arms]
        for f in as_completed(futures):
            name, counts = f.result()
            outcomes.update(counts)
            print(name, counts, flush=True)
    (a.out/'complete.json').write_text(json.dumps(dict(attempts=4800,outcomes=dict(outcomes),
         elapsed_seconds=time.monotonic()-start),indent=2)+'\n')


if __name__ == '__main__':
    main()
