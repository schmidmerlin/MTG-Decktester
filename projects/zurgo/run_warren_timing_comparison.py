"""Paired B4 N300 policy comparison against the published N1000 baseline."""
import argparse
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
import gzip
import json
from pathlib import Path
import random
import signal
import traceback
from . import run_current_main_n500 as base
from .warren_timing_policy import WarrenTimingPilot
from .warren_analysis import interval

BASELINE = Path(__file__).parent/'results/2027-01-02-b4-warren-n1000/games.jsonl.gz'
N = 300


def attempt(index):
    seed = base.SEED + index
    seat = index % 4
    try:
        signal.setitimer(signal.ITIMER_REAL, 15)
        engine = base.gc.engine
        cfg = engine.b4.High.default_config()
        cfg.limit = 30
        pod = [engine.b4.plan(seed, j)['kind'] for j in range(3)]
        deck = json.loads(base.BASE.read_text())['maindeck']
        class Bounded(WarrenTimingPilot):
            def add(self, *a, **kw):
                if sum(len(p.board) for p in self.players) >= 300:
                    raise TimeoutError('300 permanent board budget')
                return super().add(*a, **kw)
        table = Bounded(['pilot', *pod], seed, cfg)
        table.setup()
        table.starting_seat = seat
        table.prepare_sideboard(engine.DATA, [engine.COMMANDER, *deck])
        result = engine.run_table(table, 'B4', seat, cfg.limit, fixture='zurgo-b4-current-main-n500')
        events = result['events']
        summary = base.include_fetches(base.summarize(result), events, seat)
        return dict(index=index, seed=seed, seat=seat, policy=dict(table.warren_metrics), **summary)
    except TimeoutError as exc:
        return dict(index=index, seed=seed, outcome='technical_limit', reason=str(exc))
    except Exception:
        return dict(index=index, seed=seed, outcome='error', reason=traceback.format_exc())
    finally:
        signal.setitimer(signal.ITIMER_REAL, 0)


def bootstrap_difference(pairs):
    rng = random.Random(812761)
    diffs = [int(b['outcome']=='win')-int(a['outcome']=='win') for a,b in pairs]
    if not diffs:
        return None
    samples = sorted(sum(rng.choices(diffs, k=len(diffs)))/len(diffs)*100 for _ in range(5000))
    return [round(samples[125], 2), round(samples[4874], 2)]


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--out', required=True, type=Path)
    p.add_argument('--workers', type=int, default=6)
    p.add_argument('--execute', action='store_true')
    args = p.parse_args()
    with gzip.open(BASELINE, 'rt', encoding='utf8') as f:
        baseline = [g for g in map(json.loads, f) if g['outcome'] in base.VALID][:N]
    assert len(baseline)==N
    cfg = json.loads(base.BASE.read_text())
    assert base.sha(cfg['maindeck']) == cfg['deck_sha256']
    if not args.execute:
        print(f'Plan: {N} new policy games, {N} reused matched baseline games.')
        return
    args.out.mkdir(parents=True, exist_ok=False)
    manifest = dict(bracket='B4', new_games=N, reused_baseline=N,
        baseline=str(BASELINE.relative_to(base.ROOT)), deck_sha256=cfg['deck_sha256'],
        indices=[g['index'] for g in baseline], sources=base.sources(),
        policy='Warren only if no other legal main play, or refund 3 mana with 3 small nonattacking creature tokens; life >=7 and no life lock.',
        limits='15 seconds, 30 rounds, 300 permanents. No replacement of technical failures.',
        note='Same seed and seat, but action-dependent RNG can diverge. No deck changes.')
    (args.out/'manifest.json').write_text(json.dumps(manifest, indent=2)+'\n')
    with ProcessPoolExecutor(max_workers=args.workers, initializer=base.init) as pool:
        policy = list(pool.map(attempt, manifest['indices'], chunksize=1))
    with gzip.open(args.out/'policy_games.jsonl.gz', 'wt', encoding='utf8') as f:
        for g in policy:
            f.write(json.dumps(g, ensure_ascii=False)+'\n')
    if any(g['outcome']=='error' for g in policy):
        raise RuntimeError('Policy run contains errors; inspect policy_games.jsonl.gz')
    pairs = [(a,b) for a,b in zip(baseline,policy) if b['outcome'] in base.VALID]
    wins_a = sum(a['outcome']=='win' for a,b in pairs)
    wins_b = sum(b['outcome']=='win' for a,b in pairs)
    transitions = Counter(('win' if a['outcome']=='win' else 'nonwin')+' -> '+
                          ('win' if b['outcome']=='win' else 'nonwin') for a,b in pairs)
    metrics = Counter()
    for b in policy:
        metrics.update(b.get('policy', {}))
    n = len(pairs)
    summary = dict(paired_games=n, attempted_policy=N, reused_baseline=N,
        policy_outcomes=dict(Counter(g['outcome'] for g in policy)),
        baseline=dict(wins=wins_a, wr=round(100*wins_a/n, 2), wilson_95=interval(wins_a,n)),
        policy=dict(wins=wins_b, wr=round(100*wins_b/n, 2), wilson_95=interval(wins_b,n)),
        difference_pp=round(100*(wins_b-wins_a)/n, 2),
        paired_bootstrap_95_pp=bootstrap_difference(pairs),
        transitions=dict(transitions), policy_events=dict(metrics))
    (args.out/'summary.json').write_text(json.dumps(summary, indent=2)+'\n')
    print(json.dumps(summary, indent=2))


if __name__ == '__main__':
    main()
