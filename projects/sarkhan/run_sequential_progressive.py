"""Progressive provisional swaps using Drawn WR ordering and paired deck WR."""
import argparse
import hashlib
import json
from pathlib import Path

from .audit import HERE
from .run_sequential import N, SEED, paired, run_arm, save
from .run_swaps import baseline


def digest(deck):
    return hashlib.sha256(json.dumps(deck, ensure_ascii=False).encode()).hexdigest()


def next_pair(deck, incoming, outgoing, tried, visited):
    key = digest(deck)
    for i in incoming:
        if i in deck:
            continue
        for o in outgoing:
            if o not in deck or (key, i, o) in tried:
                continue
            trial = deck.copy()
            trial[trial.index(o)] = i
            if digest(trial) not in visited:
                return i, o, trial
    return None


def advance(reference, candidate):
    result = paired(reference['wins'], candidate['wins'])
    # A positive paired deck-WR difference advances the working list.
    # The p-value remains descriptive and does not gate progression.
    return result, result['delta_pp'] is not None and result['delta_pp'] > 0


def main():
    p = argparse.ArgumentParser()
    p.add_argument('--out', type=Path, required=True)
    p.add_argument('--additional-games', type=int, required=True,
                   help='Explicitly authorised additional attempt budget, in multiples of 500')
    args = p.parse_args()
    if not 0 < args.additional_games <= 15000 or args.additional_games % N:
        p.error('Budget must be a multiple of 500, at most 15000 additional attempts')
    from .preflight import check
    if not check()['ready']:
        raise SystemExit('Preflight failed')
    args.out.mkdir(parents=True, exist_ok=True)
    prior = HERE/'results/b3-sequential-n500-20270102'
    old = HERE/'results/b3-randomswap-goldspan-20270102/state.json'
    stats = json.loads(old.read_text())
    cfg, counts = stats['config'], stats['counts']
    def score(n):
        c = counts.get(n, {})
        return c.get('drawn_wins', 0) / max(1, c.get('drawn_n', 0))
    incoming = sorted(cfg['incoming'], key=lambda n: (-score(n), n))
    outgoing = sorted(cfg['eligible'] + cfg['incoming'], key=lambda n: (score(n), n))
    deck = baseline()
    reference = json.loads((prior/'arm_00.json').read_text())
    first = json.loads((prior/'arm_01.json').read_text())
    pair = next_pair(deck, incoming, outgoing, set(), {digest(deck)})
    i, o, trial = pair
    if i != 'Lathliss, Dragon Queen' or o != 'Kindred Discovery' or first['config']['deck'] != trial:
        raise SystemExit('Prior first swap no longer matches the ranking')
    comparison, better = advance(reference, first)
    if not better:
        raise SystemExit('Prior first swap does not improve paired WR')
    history = [dict(incoming=i, outgoing=o, comparison=comparison, advanced=True,
                    source='previous arm_01')]
    tried = {(digest(deck), i, o)}
    visited = {digest(deck), digest(trial)}
    deck, reference = trial, first
    used = 0
    while used + N <= args.additional_games:
        pair = next_pair(deck, incoming, outgoing, tried, visited)
        if pair is None:
            break
        i, o, trial = pair
        candidate = run_arm(args.out, f'arm_{used//N+1:03}', trial)
        comparison, better = advance(reference, candidate)
        used += N
        tried.add((digest(deck), i, o))
        visited.add(digest(trial))
        history.append(dict(incoming=i, outgoing=o, comparison=comparison,
                            advanced=better, source=f'arm_{used//N:03}'))
        if better:
            deck, reference = trial, candidate
        save(args.out/'progress.json', dict(history=history, deck=deck,
                                           additional_attempts=used, seed=SEED))
        print(i, 'for', o, comparison['delta_pp'], 'advanced', better, flush=True)
    save(args.out/'result.json', dict(history=history, deck=deck, deck_hash=digest(deck),
         additional_attempts=used, budget=args.additional_games, seed=SEED,
         stop='budget' if used == args.additional_games else 'pairs_exhausted',
         note='Positive paired WR advances a provisional list. Original baseline remains unchanged.'))


if __name__ == '__main__':
    main()
