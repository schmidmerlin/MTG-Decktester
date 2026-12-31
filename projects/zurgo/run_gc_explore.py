"""Balanced nonland B4 Game Changer exploration with shared block references."""
import argparse
from collections import Counter
from concurrent.futures import ProcessPoolExecutor, as_completed
import gzip
import json
from pathlib import Path
import random
import signal
import time
import traceback

from . import run_mana_matrix as engine
from .tutor_review_rules import TutorPilot as GcPilot
from .run_land_shortlist import BASE
from .run_b3_presence import is_land, summarize
from .land_metrics import include_fetches
from .run_b4_individual_grid import sha, sources
from .sideboard_preflight import load_pool
from .review_adapter import submitted
from tools.pool_readiness import check_pool

ROOT = Path(__file__).resolve().parents[2]
POOL = ROOT / 'projects/zurgo/experiments/b4-gc-explore'
SEED = 7100000000
BLOCKS, VARIANTS, GAMES = 6, 8, 40
VALID = {'win', 'loss', 'draw'}


def init():
    engine.init_worker()
    engine.DATA.update(json.loads((POOL / 'oracle.json').read_text()))
    engine.ManaMatrixB4 = GcPilot
    signal.signal(signal.SIGALRM, engine.alarm)


def build():
    cfg = json.loads(BASE.read_text())
    data, _ = submitted()
    data.update(load_pool()[3])
    oracle = json.loads((POOL / 'oracle.json').read_text())
    data.update(oracle)
    names = list(oracle)
    deck = cfg['maindeck']
    assert len(names) == 8 and len(deck) == 99 and cfg['lands'] == 36
    assert sha(deck) == cfg['deck_sha256']
    assert not set(names) & set(deck)
    assert all(not is_land(n, data) for n in names)
    eligible = sorted({n for n in deck if not is_land(n, data)})
    # Preserve the incumbent protection GC throughout the experiment.
    eligible.remove("Teferi's Protection")
    arms = []
    for block in range(BLOCKS):
        rng = random.Random(SEED + block)
        order = names.copy()
        rng.shuffle(order)
        for j in range(VARIANTS):
            inc = [order[(j + k) % 8] for k in range(4)]
            out = rng.sample(eligible, 4)
            replacement = dict(zip(out, inc))
            changed = [replacement.pop(n) if n in replacement else n for n in deck]
            assert not replacement and len(changed) == 99
            assert sum(is_land(n, data) for n in changed) == 36
            arms.append(dict(id=f'b{block}-v{j}', block=block, incoming=inc,
                             outgoing=out, deck=changed))
    return deck, names, eligible, arms


def play(deck, seed, seat):
    cfg = engine.b4.High.default_config()
    cfg.limit = 30
    pod = [engine.b4.plan(seed, i)['kind'] for i in range(3)]

    class Bounded(GcPilot):
        def add(self, *a, **kw):
            if sum(len(p.board) for p in self.players) >= 300:
                raise TimeoutError('300 permanent board budget')
            return super().add(*a, **kw)

    t = Bounded(['pilot', *pod], seed, cfg)
    t.setup()
    t.starting_seat = seat
    t.prepare_sideboard(engine.DATA, [engine.COMMANDER, *deck])
    result = engine.run_table(t, 'B4', seat, cfg.limit, fixture='zurgo-gc-explore')
    events = result['events']
    decisions = Counter(e['card'].rsplit('#', 1)[0] for e in events
                        if e['event'] == 'tutor_decision')
    actions = Counter(e['event'] for e in events if e['event'] in
                      ('tithe_payment', 'tithe_treasure', 'escape_cast'))
    result = include_fetches(summarize(result), events, seat)
    result.update(tutor_choices=dict(decisions), actions=dict(actions))
    return result


def execute(arm, folder):
    dest = folder / (arm['id'] + '.jsonl.gz')
    if dest.exists():
        raise RuntimeError('Existing result: ' + str(dest))
    counts = Counter()
    with gzip.open(dest, 'xt', encoding='utf8') as f:
        for i in range(GAMES):
            seed = SEED + 10000 + arm['block'] * GAMES + i
            try:
                signal.setitimer(signal.ITIMER_REAL, 15)
                row = play(arm['deck'], seed, i % 4)
            except TimeoutError as exc:
                row = dict(outcome='technical_limit', reason=str(exc))
            except Exception:
                row = dict(outcome='error', reason=traceback.format_exc())
            finally:
                signal.setitimer(signal.ITIMER_REAL, 0)
            counts[row['outcome']] += 1
            f.write(json.dumps(dict(index=i, seed=seed, seat=i % 4, **row))+'\n')
    return arm['id'], dict(counts)


def main():
    p = argparse.ArgumentParser()
    p.add_argument('--out', type=Path, required=True)
    p.add_argument('--workers', type=int, default=6)
    p.add_argument('--plan-only', action='store_true')
    args = p.parse_args()
    deck, names, eligible, arms = build()
    pre = check_pool(ROOT, names, ['projects/zurgo/pilot_validation.json'])
    if not pre['ready']:
        raise SystemExit(str(pre))
    refs = [dict(id=f'b{b}-reference', block=b, incoming=[], outgoing=[], deck=deck)
            for b in range(BLOCKS)]
    jobs = refs + arms
    assert len(jobs)*GAMES == 2160 and len(jobs)*GAMES <= 5000
    manifest = dict(metric_schema='tutor-draw-separate-board-played-v2', bracket='B4', seed=SEED, games_per_arm=GAMES, blocks=BLOCKS,
        max_games=len(jobs)*GAMES, candidates=names, eligible_out=eligible,
        reference_hash=sha(deck), sources=sources(),
        design='Six independent seed blocks; eight random balanced 4-in/4-out variants per block; '
               'one shared reference per block. No outcome-based selection. Teferi protection retained.',
        arms=[{k:v for k,v in a.items() if k != 'deck'} | {'deck_hash':sha(a['deck'])} for a in jobs])
    args.out.mkdir(parents=True, exist_ok=True)
    plan = args.out/'plan.json'
    if plan.exists() and json.loads(plan.read_text()) != manifest:
        raise SystemExit('Plan changed')
    plan.write_text(json.dumps(manifest, indent=2, ensure_ascii=False)+'\n')
    if args.plan_only:
        print('Preflight passed. 2160 maximum games; no games started.')
        return
    folder = args.out/'games'
    folder.mkdir(exist_ok=True)
    if any(folder.iterdir()):
        raise SystemExit('Results already exist; no automatic reruns.')
    start = time.monotonic()
    outcomes = Counter()
    with ProcessPoolExecutor(max_workers=args.workers, initializer=init) as ex:
        futures = [ex.submit(execute, arm, folder) for arm in jobs]
        for j, future in enumerate(as_completed(futures), 1):
            name, counts = future.result()
            outcomes.update(counts)
            print(j, '/', len(jobs), name, counts, flush=True)
    (args.out/'complete.json').write_text(json.dumps(dict(attempts=len(jobs)*GAMES,
        outcomes=dict(outcomes), elapsed_seconds=time.monotonic()-start), indent=2)+'\n')


if __name__ == '__main__':
    main()
