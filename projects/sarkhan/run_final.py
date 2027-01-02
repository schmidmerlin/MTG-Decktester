"""Fixed provisional Sarkhan list, N1000 B3. Requires explicit extended authorization."""
import argparse
import json
from collections import Counter
from pathlib import Path

from .audit import HERE
from .pilot import game
from .testboard_pilot import TestboardPilot
from .run_exploratory import oracle

DECK_FILE = HERE/'results/b3-progressive-n500-20270102/report/provisional_deck.md'
COMMANDER = 'Sarkhan, Soul Aflame'


def load_final():
    names = [n for line in DECK_FILE.read_text().splitlines() if line.strip()
             for k, n in [line.split(' ', 1)] for _ in range(int(k))]
    data = oracle()
    assert len(names) == 100 and names.count(COMMANDER) == 1
    assert all(n in data and data[n]['legalities']['commander'] == 'legal'
               and not set(data[n]['color_identity']) - set('UR') for n in names)
    assert all(k == 1 or 'Basic' in data[n]['type_line'] for n, k in Counter(names).items())
    names.remove(COMMANDER)
    return names


def main():
    p = argparse.ArgumentParser()
    p.add_argument('--out', type=Path, required=True)
    p.add_argument('--seed', type=int, required=True)
    p.add_argument('--allow-extended', action='store_true', required=True)
    args = p.parse_args()
    from .preflight import check
    if not check()['ready']:
        raise SystemExit('Preflight failed')
    deck = load_final()
    outcomes = Counter()
    with args.out.open('x') as f:
        for i in range(1000):
            try:
                result = game(args.seed+i, i % 4, pilot_class=TestboardPilot, deck=deck)
            except Exception as exc:
                result = dict(seed=args.seed+i, seat=i % 4, outcome='technical_abort',
                              error=repr(exc), events=[])
            outcomes[result['outcome']] += 1
            f.write(json.dumps(result, ensure_ascii=False)+'\n')
            if (i+1) % 100 == 0:
                f.flush()
                print(i+1, dict(outcomes), flush=True)
    print(dict(outcomes))


if __name__ == '__main__':
    main()
