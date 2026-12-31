"""N300 B4 retest after opponent-entry and Charismatic Conqueror fixes."""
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
SEED = 7400000000
TARGET, MAX_ATTEMPTS = 300, 320
VALID = {'win','loss','draw'}


def play(index):
    seed, seat = SEED + index, index % 4
    engine = gc.engine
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
        t.prepare_sideboard(engine.DATA, [engine.COMMANDER, *json.loads(BASE.read_text())['maindeck']])
        result = engine.run_table(t, 'B4', seat, cfg.limit, fixture='zurgo-conqueror-retest')
        events = result['events']
        conqueror = Counter()
        for e in events:
            if e['event'] == 'trigger_resolved' and e.get('ability') == 'Charismatic Conqueror':
                conqueror['triggers_resolved'] += 1
            elif e['event'] == 'opponent_tap':
                conqueror['opponent_taps'] += 1
        conqueror['vampires_created'] = conqueror['triggers_resolved'] - conqueror['opponent_taps']
        return dict(index=index, seed=seed, seat=seat, conqueror=dict(conqueror),
                    **include_fetches(summarize(result), events, seat))
    except TimeoutError as exc:
        return dict(index=index,seed=seed,seat=seat,outcome='technical_limit',reason=str(exc))
    except Exception:
        return dict(index=index,seed=seed,seat=seat,outcome='error',reason=traceback.format_exc())
    finally:
        signal.setitimer(signal.ITIMER_REAL, 0)


def batch(indices):
    return [play(i) for i in indices]


def main():
    p = argparse.ArgumentParser()
    p.add_argument('--out', type=Path, required=True)
    p.add_argument('--workers', type=int, default=6)
    p.add_argument('--plan-only', action='store_true')
    a = p.parse_args()
    cfg = json.loads(BASE.read_text())
    assert cfg['lands'] == 36 and len(cfg['maindeck']) == 99 and sha(cfg['maindeck']) == cfg['deck_sha256']
    pre = check_selected_pool()
    gc_pre = check_pool(ROOT, list(json.loads((gc.POOL/'oracle.json').read_text())),
                        ['projects/zurgo/pilot_validation.json'])
    if not pre['ready'] or not gc_pre['ready']:
        raise SystemExit(str((pre,gc_pre)))
    a.out.mkdir(parents=True,exist_ok=True)
    manifest = dict(bracket='B4',target_valid=TARGET,max_attempts=MAX_ATTEMPTS,seed=SEED,
        seat='index % 4',deck_source=str(BASE.relative_to(ROOT)),deck_hash=sha(cfg['maindeck']),
        sources=sources(),board_limit=300,seconds_per_game=15,
        purpose='Retest with corrected opponent entry and Charismatic Conqueror')
    (a.out/'plan.json').write_text(json.dumps(manifest,indent=2)+'\n')
    if a.plan_only:
        print('Preflight passed; no games started.')
        return
    counts = Counter()
    attempts = 0
    start = time.monotonic()
    with ProcessPoolExecutor(max_workers=a.workers,initializer=gc.init) as ex, \
            gzip.open(a.out/'games.jsonl.gz','xt') as f:
        while sum(counts[k] for k in VALID) < TARGET and attempts < MAX_ATTEMPTS:
            remaining = TARGET-sum(counts[k] for k in VALID)
            size = min(remaining,MAX_ATTEMPTS-attempts,24)
            indices = list(range(attempts,attempts+size))
            for rows in ex.map(batch,[indices[j::a.workers] for j in range(a.workers)]):
                for row in rows:
                    f.write(json.dumps(row)+'\n')
                    counts[row['outcome']] += 1
            attempts += size
            f.flush()
            if counts['error']:
                raise RuntimeError('Game error recorded; inspect raw data')
            print(attempts,dict(counts),flush=True)
    (a.out/'complete.json').write_text(json.dumps(dict(attempts=attempts,outcomes=dict(counts),
        valid=sum(counts[k] for k in VALID),seconds=time.monotonic()-start),indent=2)+'\n')
    if sum(counts[k] for k in VALID) != TARGET:
        raise SystemExit('Valid target not reached within budget')


if __name__ == '__main__':
    main()
