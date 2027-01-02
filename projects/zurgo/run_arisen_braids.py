"""B4 single-card screening against random eligible nonland cuts."""
import argparse
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
import csv
import gzip
import json
from pathlib import Path
import random
import signal
import time
import traceback

from . import run_gc_explore as gc
from .tutor_review_rules import TutorPilot
from .review_adapter import submitted
from .sideboard_preflight import load_pool
from .run_b3_presence import is_land, summarize
from .land_metrics import include_fetches
from tools.pool_readiness import check_pool

ROOT = Path(__file__).resolve().parents[2]
MAIN = ROOT / 'projects/zurgo/current_main.json'
PREVIOUS = ROOT / 'projects/zurgo/results/2027-01-01-b4-final-stride-sephiroth-n300/cards.csv'
CARD = 'Braids, Arisen Nightmare'
SEED = 9470000000
VALID = {'win', 'loss', 'draw'}


def plan():
    cfg = json.loads(MAIN.read_text())
    deck = cfg['maindeck']
    data, _ = submitted()
    data.update(load_pool()[3])
    assert CARD not in deck and len(deck) == 99
    with PREVIOUS.open() as f:
        rows = [r for r in csv.DictReader(f) if r['card'] in deck and r['drawn_wr']]
    rows.sort(key=lambda r: (-float(r['drawn_wr']), -int(r['drawn_n']), r['card']))
    protected = {r['card'] for r in rows[:20]} | {"Teferi's Protection", 'Gamble'}
    cuts = sorted(n for n in set(deck) if not is_land(n, data) and n not in protected)
    rng = random.Random(SEED)
    order = []
    while len(order) < 340:
        batch = cuts.copy()
        rng.shuffle(batch)
        order.extend(batch)
    return deck, sorted(protected), order[:340]


def init():
    gc.init()


def play(job):
    i, cut = job
    try:
        signal.setitimer(signal.ITIMER_REAL, 15)
        deck = json.loads(MAIN.read_text())['maindeck']
        deck[deck.index(cut)] = CARD
        engine = gc.engine
        cfg = engine.b4.High.default_config()
        cfg.limit = 30
        pod = [engine.b4.plan(SEED+i, j)['kind'] for j in range(3)]

        class Bounded(TutorPilot):
            def add(self, *a, **kw):
                if sum(len(p.board) for p in self.players) >= 300:
                    raise TimeoutError('300 permanent board budget')
                return super().add(*a, **kw)

        t = Bounded(['pilot', *pod], SEED+i, cfg)
        t.setup()
        t.starting_seat = i % 4
        t.prepare_sideboard(engine.DATA, [engine.COMMANDER, *deck])
        result = engine.run_table(t, 'B4', i % 4, cfg.limit, fixture='zurgo-braids-screen')
        events = result['events']
        counts = Counter(e['event'] for e in events
                         if e['event'].startswith('arisen_braids_'))
        return dict(index=i, seed=SEED+i, cut=cut, actions=dict(counts),
                    **include_fetches(summarize(result), events, i % 4))
    except TimeoutError as e:
        return dict(index=i, cut=cut, outcome='technical_limit', reason=str(e))
    except Exception:
        return dict(index=i, cut=cut, outcome='error', reason=traceback.format_exc())
    finally:
        signal.setitimer(signal.ITIMER_REAL, 0)


def main():
    p = argparse.ArgumentParser()
    p.add_argument('--out', type=Path, required=True)
    p.add_argument('--workers', type=int, default=6)
    p.add_argument('--execute', action='store_true')
    a = p.parse_args()
    deck, protected, cuts = plan()
    pre = check_pool(ROOT, [CARD], ['projects/zurgo/pilot_validation.json'])
    if not pre['ready']:
        raise SystemExit(str(pre))
    if not a.execute:
        print('Ready: 300 valid B4 games, maximum 340 attempts.')
        return
    a.out.mkdir(parents=True, exist_ok=False)
    manifest = dict(card=CARD, bracket='B4', seed=SEED, target=300, max_attempts=340,
                    protected=protected, cuts=cuts, deck=deck,
                    method='One random eligible nonland cut per game, shuffled balanced bags.')
    (a.out/'manifest.json').write_text(json.dumps(manifest, indent=2, ensure_ascii=False)+'\n')
    counts = Counter()
    start = time.monotonic()
    with ProcessPoolExecutor(max_workers=a.workers, initializer=init) as pool, gzip.open(a.out/'games.jsonl.gz', 'xt', encoding='utf8') as log:
        i = 0
        while sum(counts[k] for k in VALID) < 300:
            size = min(24, 300-sum(counts[k] for k in VALID), 340-i)
            if size <= 0:
                raise RuntimeError('Attempt budget exhausted')
            for r in pool.map(play, [(j, cuts[j]) for j in range(i, i+size)], chunksize=1):
                log.write(json.dumps(r, ensure_ascii=False)+'\n')
                counts[r['outcome']] += 1
                if r['outcome'] == 'error':
                    log.flush()
                    raise RuntimeError(r['reason'])
            i += size
            log.flush()
            if i % 72 < size:
                print('Attempts', i, 'outcomes', dict(counts), flush=True)
    (a.out/'complete.json').write_text(json.dumps(dict(attempts=i, outcomes=dict(counts),
                                   seconds=time.monotonic()-start), indent=2)+'\n')
    print(dict(counts), flush=True)


if __name__ == '__main__':
    main()
