"""Nine targeted land swaps, with 300 new attempts per arm and a shared reference."""
import argparse
from concurrent.futures import ProcessPoolExecutor, as_completed
import hashlib
import json
from pathlib import Path
import time

from . import run_land_shortlist as previous
from .run_b4_individual_grid import sha, sources

ROOT = Path(__file__).resolve().parents[2]
OLD = ROOT/'projects/zurgo/results/2026-12-31-b4-land-shortlist'
IN = ['Windswept Heath', 'Polluted Delta', 'Scalding Tarn']
OUT = ['Savai Triome', 'Mountain', 'Mana Confluence']
SEED = 6800000000
N = 300
CAP = 3000


def build():
    cfg = json.loads(previous.BASE.read_text())
    deck = cfg['maindeck']
    old = json.loads((OLD/'plan.json').read_text())
    assert sha(deck) == old['reference_hash']
    # The previous run predates the fetch-source metric fix. No gameplay
    # source may differ from its manifest.
    allowed = {'projects/zurgo/land_metrics.py', 'projects/zurgo/land_metrics_tests.py'}
    for path, digest in old['sources'].items():
        actual = hashlib.sha256((ROOT/path).read_bytes()).hexdigest()
        if actual != digest and path not in allowed:
            raise ValueError('Incompatible gameplay source: ' + path)
    arms = [dict(id='reference', deck=deck, incoming=None, outgoing=None)]
    for inc in IN:
        assert inc not in deck
        for cut in OUT:
            assert cut in deck
            d = deck.copy()
            d[d.index(cut)] = inc
            arms.append(dict(id=f'pair-{len(arms):02d}', deck=d, incoming=inc, outgoing=cut))
    assert len(arms)*N == CAP
    return arms, old


def init():
    previous.SEED = SEED
    previous.init()


def execute(arm, directory):
    previous.SEED = SEED
    return previous.execute_arm(arm, directory)


def main():
    p = argparse.ArgumentParser()
    p.add_argument('--out', type=Path, required=True)
    p.add_argument('--workers', type=int, default=6)
    p.add_argument('--plan-only', action='store_true')
    a = p.parse_args()
    arms, old = build()
    check = previous.engine.check_selected_pool()
    if not check['ready']:
        raise SystemExit(str(check))
    a.out.mkdir(parents=True, exist_ok=True)
    plan = dict(bracket='B4', new_attempts_per_arm=N, seed=SEED, max_new_games=CAP,
                reference_hash=sha(arms[0]['deck']), sources=sources(),
                prior_plan_sha256=hashlib.sha256((OLD/'plan.json').read_bytes()).hexdigest(),
                prior_run=str(OLD.relative_to(ROOT)), metric_schema='fetch-source-inclusive-v2',
                arms=[{k:v for k,v in x.items() if k != 'deck'} |
                      {'deck_hash':sha(x['deck'])} for x in arms],
                note='Six pairs have prior samples. Scalding Tarn has no prior sample in this cohort. '
                     'One shared reference; no retries or further extensions.')
    path = a.out/'plan.json'
    if path.exists():
        if json.loads(path.read_text()) != plan:
            raise SystemExit('Plan mismatch')
    else:
        path.write_text(json.dumps(plan, indent=2, ensure_ascii=False)+'\n')
    if a.plan_only:
        print('Plan only: 9 x 300 + 300 reference = 3000 new attempts')
        return
    games = a.out/'games'
    games.mkdir(exist_ok=True)
    if any(games.iterdir()):
        raise SystemExit('Existing games. No automatic retries.')
    start = time.monotonic()
    init()
    print('Reference', execute(arms[0], games), flush=True)
    results = {}
    with ProcessPoolExecutor(max_workers=a.workers, initializer=init) as pool:
        futures = [pool.submit(execute, arm, games) for arm in arms[1:]]
        for future in as_completed(futures):
            key, counts = future.result()
            results[key] = counts
            print('Completed', key, len(results), '/ 9', counts, flush=True)
    (a.out/'complete.json').write_text(json.dumps(dict(
        attempts=CAP, elapsed_seconds=time.monotonic()-start, outcomes=results),
        indent=2)+'\n')


if __name__ == '__main__':
    main()
