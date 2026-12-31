"""Bounded Zurgo B4 5 x 6 land shortlist, with one shared reference."""
import argparse
from collections import Counter
from concurrent.futures import ProcessPoolExecutor, as_completed
import gzip
import json
from pathlib import Path
import signal
import time

from . import run_mana_matrix as engine
from .mana_matrix_rules import ManaMatrixB4
from .run_b4_individual_grid import sha, sources

ROOT = Path(__file__).resolve().parents[2]
BASE = ROOT / 'projects/zurgo/experiments/b4-36-land-revert/list.json'
IN = ['Verdant Catacombs', 'Polluted Delta', 'Windswept Heath', 'Flooded Strand', 'Ancient Tomb']
OUT = ['Mountain', 'Arena of Glory', 'Savai Triome', 'Caves of Koilos',
       'Malakir Rebirth // Malakir Mire', 'Mana Confluence']
SEED = 6700000000
N = 300
VALID = {'win', 'loss', 'draw'}
CAP = 9300


class SafePilot(ManaMatrixB4):
    def intercept(self, i, why, targets):
        result = super().intercept(i, why, targets)
        return result or (why == 'removal' and any(self.owner(x) is None for x in targets))


def init():
    engine.init_worker()
    engine.ManaMatrixB4 = SafePilot
    engine.SEED = SEED
    signal.signal(signal.SIGALRM, engine.alarm)


def build():
    cfg = json.loads(BASE.read_text())
    deck = cfg['maindeck']
    assert cfg['lands'] == 36 and sha(deck) == cfg['deck_sha256']
    arms = [dict(id='reference', deck=deck, incoming=None, outgoing=None)]
    for inc in IN:
        assert inc not in deck
        for cut in OUT:
            assert cut in deck
            d = deck.copy()
            d[d.index(cut)] = inc
            arms.append(dict(id=f'pair-{len(arms):02d}', deck=d, incoming=inc, outgoing=cut))
    assert len(arms) * N == CAP
    return cfg, arms


def execute_arm(arm, directory):
    path = directory / (arm['id'] + '.jsonl.gz')
    if path.exists():
        raise RuntimeError('Existing arm file; no automatic reruns: ' + str(path))
    tmp = path.with_suffix('.partial')
    counts = Counter()
    with gzip.open(tmp, 'wt', encoding='utf8') as f:
        for i in range(N):
            r = engine.attempt(arm['deck'], i)
            counts[r['outcome']] += 1
            f.write(json.dumps(dict(index=i, seed=SEED+i, seat=i % 4, **r), ensure_ascii=False)+'\n')
            if r['outcome'] == 'error':
                raise RuntimeError(arm['id'] + ': ' + str(r.get('reason')))
    tmp.replace(path)
    return arm['id'], dict(counts)


def main():
    p = argparse.ArgumentParser()
    p.add_argument('--out', type=Path, required=True)
    p.add_argument('--workers', type=int, default=6)
    p.add_argument('--plan-only', action='store_true')
    args = p.parse_args()
    cfg, arms = build()
    pre = engine.check_selected_pool()
    if not pre['ready']:
        raise SystemExit(str(pre))
    args.out.mkdir(parents=True, exist_ok=True)
    manifest = dict(bracket='B4', n=N, seed=SEED, max_games=CAP,
        reference_reused=True, reference_hash=sha(arms[0]['deck']),
        sources=sources(), arms=[{k:v for k,v in a.items() if k != 'deck'} |
            {'deck_hash':sha(a['deck'])} for a in arms],
        metric_schema='fetch-inclusive-v1',
        note='30 one-for-one arms plus one shared reference. No retries or extensions. '
             'Matched indices, seats and opponents. Technical limits excluded from WR.')
    mp = args.out / 'plan.json'
    if mp.exists():
        if json.loads(mp.read_text()) != manifest:
            raise SystemExit('Plan changed')
    else:
        mp.write_text(json.dumps(manifest, indent=2, ensure_ascii=False)+'\n')
    if args.plan_only:
        print('Plan: 30 x 300 + 300 reference = 9300 maximum; no games started')
        return
    games = args.out / 'games'
    games.mkdir(exist_ok=True)
    if any(games.iterdir()):
        raise SystemExit('Existing game files. Inspect before any further execution; no automatic retries.')
    start = time.monotonic()
    init()
    print('Reference', execute_arm(arms[0], games), flush=True)
    completed = {}
    with ProcessPoolExecutor(max_workers=args.workers, initializer=init) as ex:
        futures = {ex.submit(execute_arm, a, games):a['id'] for a in arms[1:]}
        for fut in as_completed(futures):
            name, counts = fut.result()
            completed[name] = counts
            print('Completed', name, len(completed), '/ 30', counts, flush=True)
    (args.out/'complete.json').write_text(json.dumps(dict(
        arms=31, attempts=CAP, elapsed_seconds=time.monotonic()-start,
        outcomes=completed), indent=2)+'\n')
    print('Complete', CAP, 'attempts', flush=True)


if __name__ == '__main__':
    main()
