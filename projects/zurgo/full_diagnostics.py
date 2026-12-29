"""Exactly ten diagnostic games per profile after the integration preflight."""
import argparse
import json
from collections import Counter
from pathlib import Path
from .full_adapter import full_game
from .full_preflight import run


def diagnostic(bracket, seed, seat):
    result = full_game(bracket, seed, seat=seat)
    counts = Counter(e['event'] for e in result['events'])
    stack = []
    for e in result['events']:
        if e['event'] == 'stack_push':
            stack.append(e['label'])
        elif e['event'] == 'stack_pop':
            if not stack or stack.pop() != e['label']:
                raise RuntimeError(f'Unbalanced spell stack: {bracket} {seed}')
    if stack:
        raise RuntimeError(f'Unclosed spell stack: {bracket} {seed}')
    if result['outcome'] == 'limit':
        raise RuntimeError(f'Technical limit: {bracket} {seed}')
    casts = Counter(e['card'].rsplit('#', 1)[0] for e in result['events']
                    if e['event'] == 'cast')
    abilities = Counter(e['ability'] for e in result['events']
                        if e['event'] == 'trigger_resolved')
    lands = Counter(e['card'].rsplit('#', 1)[0] for e in result['events']
                    if e['event'] == 'land')
    return {k: result[k] for k in ('bracket', 'seed', 'seat', 'outcome', 'round', 'reason')} | {
        'events': dict(counts), 'casts': dict(casts), 'triggers': dict(abilities),
        'lands': dict(lands),
        'card_evaluation_ready': False}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--out', required=True, type=Path)
    args = parser.parse_args()
    if args.out.exists():
        raise FileExistsError(args.out)
    run()
    games = [diagnostic(bracket, start + i, i % 4)
             for bracket, start in (('B3', 810), ('B4', 910)) for i in range(10)]
    with args.out.open('x', encoding='utf8') as f:
        json.dump({'purpose': 'integration diagnostics, no strength estimate',
                   'games': games}, f, indent=2, ensure_ascii=False)
        f.write('\n')
    for bracket in ('B3', 'B4'):
        print(bracket, dict(Counter(g['outcome'] for g in games if g['bracket'] == bracket)))


if __name__ == '__main__':
    main()
