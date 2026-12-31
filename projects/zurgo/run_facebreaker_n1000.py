"""Explicitly requested N1000 Zurgo B4 main-deck retest."""
import argparse
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
import gzip
import json
from pathlib import Path
import signal
import time
import traceback

from . import run_gc_explore as gc
from .gc_explore_rules import GcPilot
from .run_land_shortlist import BASE
from .run_b4_individual_grid import sha, sources
from .run_b3_presence import summarize
from .land_metrics import include_fetches
from .sideboard_preflight import check_selected_pool
from tools.pool_readiness import check_pool

ROOT = Path(__file__).resolve().parents[2]
SEED = 7300000000
N = 1000


def play(deck, index):
    engine = gc.engine
    seed, seat = SEED + index, index % 4
    try:
        signal.setitimer(signal.ITIMER_REAL, 15)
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
        result = engine.run_table(t, 'B4', seat, cfg.limit, fixture='zurgo-facebreaker-n1000')
        events = result['events']
        face = Counter()
        exiled = set()
        for e in events:
            kind = e['event']
            if kind == 'trigger_resolved' and e.get('ability') == 'Professional Face-Breaker':
                face['treasure_triggers'] += 1
            if kind == 'exile_playable' and e.get('source') == 'Professional Face-Breaker':
                face['exile_activations'] += 1
                exiled.add(e['card'])
            if kind in ('cast', 'land') and e.get('card') in exiled:
                face['exiled_cards_played'] += 1
                exiled.remove(e['card'])
        face['unplayed_exiles'] += len(exiled)
        return dict(index=index, seed=seed, seat=seat, facebreaker=dict(face),
                    **include_fetches(summarize(result), events, seat))
    except TimeoutError as exc:
        return dict(index=index, seed=seed, seat=seat, outcome='technical_limit', reason=str(exc))
    except Exception:
        return dict(index=index, seed=seed, seat=seat, outcome='error', reason=traceback.format_exc())
    finally:
        signal.setitimer(signal.ITIMER_REAL, 0)


def batch(job):
    deck, start, stop = job
    return [play(deck, i) for i in range(start, stop)]


def main():
    p = argparse.ArgumentParser()
    p.add_argument('--out', type=Path, required=True)
    p.add_argument('--workers', type=int, default=6)
    p.add_argument('--plan-only', action='store_true')
    a = p.parse_args()
    cfg = json.loads(BASE.read_text())
    deck = cfg['maindeck']
    assert len(deck) == 99 and sha(deck) == cfg['deck_sha256'] and cfg['lands'] == 36
    pre = check_selected_pool()
    gc_pre = check_pool(ROOT, list(json.loads((gc.POOL/'oracle.json').read_text())),
                        ['projects/zurgo/pilot_validation.json'])
    if not pre['ready'] or not gc_pre['ready']:
        raise SystemExit(str((pre, gc_pre)))
    manifest = dict(bracket='B4', attempts=N, seed=SEED, seats='index % 4',
                    deck_hash=sha(deck), deck_source=str(BASE.relative_to(ROOT)),
                    sources=sources(), board_limit=300, seconds_per_game=15,
                    policy='Face-Breaker split targets and postcombat Treasure activation')
    a.out.mkdir(parents=True, exist_ok=True)
    mf = a.out/'plan.json'
    if mf.exists() and json.loads(mf.read_text()) != manifest:
        raise SystemExit('Plan changed')
    mf.write_text(json.dumps(manifest, indent=2)+'\n')
    if a.plan_only:
        print('Preflight passed; no games started.')
        return
    dest = a.out/'games.jsonl.gz'
    if dest.exists():
        raise SystemExit('Existing results; no automatic reruns')
    start = time.monotonic()
    counts = Counter()
    with ProcessPoolExecutor(max_workers=a.workers, initializer=gc.init) as ex, gzip.open(dest, 'xt') as f:
        for rows in ex.map(batch, [(deck, i, min(i+25,N)) for i in range(0,N,25)]):
            for row in rows:
                counts[row['outcome']] += 1
                f.write(json.dumps(row)+'\n')
            f.flush()
            print(sum(counts.values()), '/', N, dict(counts), flush=True)
    (a.out/'complete.json').write_text(json.dumps(dict(attempts=N,outcomes=dict(counts),
        seconds=time.monotonic()-start),indent=2)+'\n')


if __name__ == '__main__':
    main()
