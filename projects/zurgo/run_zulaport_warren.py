"""Matched B4 N500 Warren Soultrader versus Zulaport Cutthroat."""
import argparse
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
import gzip
import json
from pathlib import Path
import signal
import traceback
from . import run_current_main_n500 as base
from .tutor_review_rules import TutorPilot
from .sideboard_preflight import load_pool, check_selected_pool
from .run_warren_timing_comparison import bootstrap_difference
from .build_standard_reports import interval
from tools.pool_readiness import check_pool

SEED = 9510000000
TARGET = 500
CAP = 550


def decks():
    a = json.loads(base.BASE.read_text())['maindeck']
    assert a.count('Warren Soultrader') == 1 and 'Zulaport Cutthroat' not in a
    b = a.copy()
    b[b.index('Warren Soultrader')] = 'Zulaport Cutthroat'
    return a, b


def attempt_pair(i):
    seed, seat = SEED+i, i%4
    results = []
    for deck in decks():
        try:
            signal.setitimer(signal.ITIMER_REAL, 15)
            engine = base.gc.engine
            cfg = engine.b4.High.default_config()
            cfg.limit = 30
            pod = [engine.b4.plan(seed, j)['kind'] for j in range(3)]
            class Bounded(TutorPilot):
                def add(self, *a, **kw):
                    if sum(len(p.board) for p in self.players) >= 300:
                        raise TimeoutError('300 permanent board budget')
                    return super().add(*a, **kw)
            t = Bounded(['pilot', *pod], seed, cfg)
            t.setup()
            t.starting_seat = seat
            t.prepare_sideboard(engine.DATA, [engine.COMMANDER, *deck])
            result = engine.run_table(t, 'B4', seat, cfg.limit, fixture='zurgo-zulaport-warren')
            events = result['events']
            results.append(dict(index=i, seed=seed, seat=seat,
                **base.include_fetches(base.summarize(result), events, seat)))
        except TimeoutError as exc:
            results.append(dict(index=i, seed=seed, seat=seat, outcome='technical_limit', reason=str(exc)))
        except Exception:
            results.append(dict(index=i, seed=seed, seat=seat, outcome='error', reason=traceback.format_exc()))
        finally:
            signal.setitimer(signal.ITIMER_REAL, 0)
    return results


def main():
    p = argparse.ArgumentParser()
    p.add_argument('--out', type=Path, required=True)
    p.add_argument('--workers', type=int, default=6)
    p.add_argument('--execute', action='store_true')
    args = p.parse_args()
    a, b = decks()
    assert len(a) == len(b) == 99
    assert base.sha(a) == json.loads(base.BASE.read_text())['deck_sha256']
    checks = [check_selected_pool(), check_pool(base.ROOT, ['Zulaport Cutthroat'],
              ['projects/zurgo/pilot_validation.json'])]
    if not all(c['ready'] for c in checks):
        raise SystemExit(str(checks))
    if not args.execute:
        print('Preflight passed. 500 matched pairs, maximum 550 attempts per arm.')
        return
    args.out.mkdir(parents=True, exist_ok=False)
    manifest = dict(bracket='B4', target=TARGET, max_attempts_per_arm=CAP, seed=SEED,
        commander='Zurgo Stormrender', deck=b, deck_sha256=base.sha(b),
        baseline_deck=a, baseline_sha256=base.sha(a), sources=base.sources(),
        reference='projects/zurgo/current_main.json', pilot='TutorPilot',
        turn_limit=30, seconds_per_game=15, board_limit=300,
        method='One-for-one Warren to Zulaport; matched seeds and seats. RNG may diverge after actions.')
    (args.out/'manifest.json').write_text(json.dumps(manifest, indent=2, ensure_ascii=False)+'\n')
    pairs, counts = [], [Counter(), Counter()]
    with ProcessPoolExecutor(max_workers=args.workers, initializer=base.init) as pool, \
         gzip.open(args.out/'baseline_games.jsonl.gz', 'wt') as fa, \
         gzip.open(args.out/'games.jsonl.gz', 'wt') as fb:
        i = 0
        while len(pairs) < TARGET:
            size = min(24, TARGET-len(pairs), CAP-i)
            if size <= 0:
                raise RuntimeError('Attempt budget exhausted')
            for a_game, b_game in pool.map(attempt_pair, range(i, i+size), chunksize=1):
                for j, (g, f) in enumerate(zip((a_game,b_game),(fa,fb))):
                    f.write(json.dumps(g, ensure_ascii=False)+'\n')
                    counts[j][g['outcome']] += 1
                    if g['outcome'] == 'error':
                        raise RuntimeError(g['reason'])
                if a_game['outcome'] in base.VALID and b_game['outcome'] in base.VALID:
                    pairs.append((a_game,b_game))
            i += size
            fa.flush()
            fb.flush()
            if i%120 < size:
                print('Attempts per arm',i,'valid pairs',len(pairs),flush=True)
    wins = [sum(pair[j]['outcome']=='win' for pair in pairs) for j in (0,1)]
    n = len(pairs)
    transitions = Counter(('win' if a['outcome']=='win' else 'nonwin')+' -> '+
                          ('win' if b['outcome']=='win' else 'nonwin') for a,b in pairs)
    def arm(j):
        wr, lo, hi = interval(wins[j], n)
        return dict(wins=wins[j], n=n, wr=wr, wilson_95=[lo,hi], outcomes=dict(counts[j]))
    summary = dict(pairs=n, attempts_per_arm=i, baseline=arm(0), zulaport=arm(1),
        difference_pp=round(100*(wins[1]-wins[0])/n,2),
        paired_bootstrap_95_pp=bootstrap_difference(pairs), transitions=dict(transitions))
    (args.out/'paired_summary.json').write_text(json.dumps(summary,indent=2)+'\n')
    print(json.dumps(summary,indent=2))


if __name__ == '__main__':
    main()
