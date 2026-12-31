"""Bounded B4 single-slot screening. One shared reference, 300 valid pairs/card."""
import argparse
from collections import Counter
from concurrent.futures import ProcessPoolExecutor, as_completed
import csv
import gzip
import json
import random
import signal
import time
import traceback
from pathlib import Path
from . import run_gc_explore as gc
from .tutor_review_rules import TutorPilot
from .run_land_shortlist import BASE
from .run_b4_individual_grid import sha, sources
from .run_b3_presence import is_land, summarize
from .land_metrics import include_fetches
from .sideboard_preflight import load_pool
from tools.pool_readiness import check_pool

ROOT = Path(__file__).resolve().parents[2]
CANDIDATES = ["Jeska's Will", "Bolas's Citadel", 'The One Ring', 'Orcish Bowmasters']
SEED, N, MAX_ATTEMPTS = 8420000000, 300, 320
VALID = {'win', 'loss', 'draw'}


def plan():
    from .review_adapter import submitted
    from .tutor_review_rules import BASELINE
    deck = json.loads(BASE.read_text())['maindeck']
    data, _ = submitted()
    data.update(load_pool()[3])
    with BASELINE.open() as f:
        rows = [r for r in csv.DictReader(f) if r['origin'] == 'Main'
                and r['card'] in deck and r['drawn_wr']]
    rows.sort(key=lambda r: (-float(r['drawn_wr']), -int(r['drawn_n']), r['card']))
    protected = {r['card'] for r in rows[:20]} | {"Teferi's Protection"}
    cuts = sorted(n for n in set(deck) if not is_land(n, data) and n not in protected)
    assert len(deck) == 99 and len(cuts) >= 20 and not set(CANDIDATES) & set(deck)
    rng, order = random.Random(SEED), []
    while len(order) < MAX_ATTEMPTS:
        block = cuts.copy()
        rng.shuffle(block)
        order.extend(block)
    return deck, sorted(protected), cuts, order[:MAX_ATTEMPTS]


def init():
    gc.init()
    signal.signal(signal.SIGALRM, gc.engine.alarm)


def attempt(job):
    name, i, cut = job
    try:
        signal.setitimer(signal.ITIMER_REAL, 15)
        deck = json.loads(BASE.read_text())['maindeck']
        if name != 'reference':
            deck[deck.index(cut)] = name
        engine = gc.engine
        cfg = engine.b4.High.default_config()
        cfg.limit = 30
        pod = [engine.b4.plan(SEED+i, j)['kind'] for j in range(3)]
        class Bounded(TutorPilot):
            def add(self, *a, **kw):
                if sum(len(p.board) for p in self.players) >= 300:
                    raise TimeoutError('board limit')
                return super().add(*a, **kw)
        t = Bounded(['pilot', *pod], SEED+i, cfg)
        t.setup()
        t.starting_seat = i % 4
        t.prepare_sideboard(engine.DATA, [engine.COMMANDER, *deck])
        result = engine.run_table(t, 'B4', i % 4, cfg.limit, fixture='zurgo-gc-finalists')
        events = result['events']
        row = include_fetches(summarize(result), events, i % 4)
        return dict(index=i, seed=SEED+i, seat=i % 4, cut=cut, **row)
    except TimeoutError as exc:
        return dict(index=i, outcome='technical_limit', reason=str(exc))
    except Exception:
        return dict(index=i, outcome='error', reason=traceback.format_exc())
    finally:
        signal.setitimer(signal.ITIMER_REAL, 0)


def execute(name, cuts, folder):
    counts = Counter()
    with gzip.open(folder / (name.replace(' ', '_') + '.jsonl.gz'), 'xt', encoding='utf8') as f:
        for i, cut in enumerate(cuts):
            row = attempt((name, i, cut))
            counts[row['outcome']] += 1
            f.write(json.dumps(row, ensure_ascii=False) + '\n')
    return name, dict(counts)


def main():
    p = argparse.ArgumentParser()
    p.add_argument('--out', type=Path, required=True)
    p.add_argument('--workers', type=int, default=5)
    p.add_argument('--execute', action='store_true')
    p.add_argument('--reuse-reference', type=Path)
    args = p.parse_args()
    deck, protected, eligible, cuts = plan()
    pre = check_pool(ROOT, CANDIDATES, ['projects/zurgo/pilot_validation.json'])
    if not pre['ready']:
        raise SystemExit(str(pre))
    manifest = dict(bracket='B4', seed=SEED, valid_pairs_requested=N,
                    max_attempts_per_arm=MAX_ATTEMPTS,
                    max_games=(len(CANDIDATES)+1)*MAX_ATTEMPTS,
                    candidates=CANDIDATES, protected=protected, eligible_cuts=eligible,
                    cuts=cuts, reference_hash=sha(deck), sources=sources(),
                    design='Single nonland cuts, common balanced cut sequence and seeds, incumbent retained; shared reference.')
    assert manifest['max_games'] <= 5000
    args.out.mkdir(parents=True, exist_ok=True)
    path = args.out / 'plan.json'
    if path.exists() and json.loads(path.read_text()) != manifest:
        raise SystemExit('Plan changed')
    path.write_text(json.dumps(manifest, indent=2, ensure_ascii=False)+'\n')
    if not args.execute:
        print('Preflight passed; no games started.')
        return
    folder = args.out / 'games'
    folder.mkdir(exist_ok=True)
    if any(folder.iterdir()):
        raise SystemExit('Existing results; no automatic reruns.')
    start = time.monotonic()
    counts = {}
    names = ['reference', *CANDIDATES]
    if args.reuse_reference:
        import shutil
        old = json.loads((args.reuse_reference / 'plan.json').read_text())
        if old['seed'] != SEED or old['cuts'] != cuts or old['reference_hash'] != sha(deck):
            raise SystemExit('Reference does not match the seed, cuts and deck.')
        shutil.copyfile(args.reuse_reference / 'games/reference.jsonl.gz', folder / 'reference.jsonl.gz')
        names.remove('reference')
    with ProcessPoolExecutor(max_workers=args.workers, initializer=init) as pool:
        jobs = [pool.submit(execute, name, cuts, folder) for name in names]
        for f in as_completed(jobs):
            name, result = f.result()
            counts[name] = result
            print(name, result, flush=True)
    (args.out/'complete.json').write_text(json.dumps(dict(counts=counts, seconds=time.monotonic()-start),indent=2,ensure_ascii=False)+'\n')


if __name__ == '__main__':
    main()
