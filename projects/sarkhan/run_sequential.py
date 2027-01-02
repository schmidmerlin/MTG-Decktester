"""Bounded paired N500 Sarkhan swaps. Never changes the confirmed baseline."""
import argparse
import hashlib
import json
import math
from collections import Counter
from pathlib import Path

from .audit import HERE
from .pilot import game
from .run_exploratory import oracle, is_land
from .run_swaps import baseline, record, METRICS
from .testboard_pilot import TestboardPilot

N = 500
MAX_ARMS = 10  # One reference and nine candidate arms, including all attempts.
SEED = 4100000
ALPHA = .05 / (MAX_ARMS - 1)


def paired(reference, candidate):
    pairs = [(a, b) for a, b in zip(reference, candidate) if a in (0, 1) and b in (0, 1)]
    n = len(pairs)
    gain = sum(a == 0 and b == 1 for a, b in pairs)
    loss = sum(a == 1 and b == 0 for a, b in pairs)
    discordant = gain + loss
    p = min(1., 2 * sum(math.comb(discordant, k) for k in range(min(gain, loss) + 1))
            / (2 ** discordant)) if discordant else 1.
    return dict(pairs=n, gains=gain, losses=loss, delta_pp=100 * (gain-loss)/n if n else None,
                p_exact=p, confirmed=bool(n and gain > loss and p < ALPHA))


def save(path, obj):
    tmp = path.with_suffix('.tmp')
    tmp.write_text(json.dumps(obj, ensure_ascii=False, separators=(',', ':')) + '\n')
    tmp.replace(path)


def run_arm(folder, label, deck):
    path = folder / (label + '.json')
    cfg = dict(deck=deck, seed=SEED, n=N)
    if path.exists():
        arm = json.loads(path.read_text())
        if arm['config'] != cfg:
            raise ValueError('Arm configuration mismatch')
    else:
        arm = dict(config=cfg, outcomes={}, counts={n: {} for n in set(deck) | {'Sarkhan, Soul Aflame'}},
                   wins=[], errors=[])
    counts = {n: Counter(v) for n, v in arm['counts'].items()}
    outcomes = Counter(arm['outcomes'])
    for i in range(len(arm['wins']), N):
        try:
            result = game(SEED+i, i % 4, pilot_class=TestboardPilot, deck=deck)
            record(result, deck, counts, outcomes, arm['wins'])
        except Exception as exc:
            outcomes['technical_abort'] += 1
            arm['wins'].append(None)
            arm['errors'].append(dict(seed=SEED+i, error=repr(exc)))
            arm.update(counts=counts, outcomes=outcomes)
            save(path, arm)
            raise RuntimeError(f'Technical abort {SEED+i}: {exc}') from exc
        arm.update(counts=counts, outcomes=outcomes)
        if (i+1) % 25 == 0 or i+1 == N:
            save(path, arm)
    return arm


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--out', type=Path, required=True)
    args = parser.parse_args()
    from .preflight import check
    if not check()['ready']:
        raise SystemExit('Preflight failed')
    args.out.mkdir(parents=True, exist_ok=True)
    source = HERE / 'results/b3-randomswap-goldspan-20270102'
    prior = json.loads((source / 'state.json').read_text())
    cfg, stats = prior['config'], prior['counts']
    def drawn(n):
        v = stats.get(n, {})
        return v.get('drawn_wins', 0) / max(1, v.get('drawn_n', 0))
    incoming = sorted(cfg['incoming'], key=lambda n: (-drawn(n), n))
    outgoing = sorted(cfg['eligible'], key=lambda n: (drawn(n), n))
    deck = baseline()
    reference = run_arm(args.out, 'arm_00', deck)
    history = []
    tried = set()
    arms = 1
    while arms < MAX_ARMS:
        pair = next(((i, o) for i in incoming if i not in deck
                     for o in outgoing if o in deck and (i, o) not in tried), None)
        if pair is None:
            break
        i, o = pair
        trial = deck.copy()
        trial[trial.index(o)] = i
        candidate = run_arm(args.out, f'arm_{arms:02}', trial)
        comparison = paired(reference['wins'], candidate['wins'])
        history.append(dict(arm=arms, incoming=i, outgoing=o, comparison=comparison,
                            reference_outcomes=reference['outcomes'], outcomes=candidate['outcomes']))
        tried.add((i, o))
        if comparison['confirmed']:
            deck, reference = trial, candidate
        arms += 1
        save(args.out / 'progress.json', dict(history=history, deck=deck, attempts=arms*N))
        print(arms, i, 'for', o, comparison, flush=True)
    digest = hashlib.sha256(json.dumps(deck, ensure_ascii=False).encode()).hexdigest()
    save(args.out / 'result.json', dict(n=N, max_games=MAX_ARMS*N, games=arms*N,
         seed=SEED, alpha=ALPHA, history=history, deck=deck, deck_hash=digest,
         stop='budget' if arms == MAX_ARMS else 'pairs_exhausted',
         incoming_order=incoming, outgoing_order=outgoing))
    print('Finished', arms*N, 'games', flush=True)


if __name__ == '__main__':
    main()
