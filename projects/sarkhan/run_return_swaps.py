"""Bounded B3 return-candidate screen with paired seeds and finalist extensions."""
import argparse
import csv
import gzip
import json
import time
from collections import Counter
from concurrent.futures import ProcessPoolExecutor, as_completed
from pathlib import Path

from .audit import HERE
from .run_final import load_final, COMMANDER
from .run_swaps import baseline, record, METRICS
from .run_exploratory import oracle, is_land
from .run_sequential import paired
from .pilot import game
from .testboard_pilot import TestboardPilot

FIXED = ['Vandalblast', 'Ruby Medallion', "Jeska's Will"]
SEED = 6200000
SCREEN, FINAL, FINALISTS, CAP = 30, 300, 4, 5000


def plan():
    final, original = load_final(), baseline()
    main = set(final)
    data = oracle()
    protected = set(json.loads((HERE/'protected_exploration.json').read_text()))
    with (HERE/'results/b3-randomswap-goldspan-20270102/report/cards.csv').open() as f:
        pool = list(csv.DictReader(f))
    top = sorted((r for r in pool if r['card'] not in main | set(FIXED) | {COMMANDER}
                  and r['drawn_wr'] and int(r['drawn_n']) >= 20),
                 key=lambda r: (-float(r['drawn_wr']), r['card']))[:5]
    incoming = FIXED + [r['card'] for r in top]
    with (HERE/'results/b3-final-n1000-20270102/report/cards.csv').open() as f:
        latest = list(csv.DictReader(f))
    weak = sorted((r for r in latest if r['card'] in main and r['card'] not in protected
                   and not is_land(r['card'], data) and r['drawn_wr']),
                  key=lambda r: (float(r['drawn_wr']), r['card']))[:5]
    promoted = sorted(main - set(original))
    outgoing = list(dict.fromkeys([r['card'] for r in weak] + promoted))
    assert len(incoming) == 8 and len(set(incoming)) == 8 and not main.intersection(incoming)
    assert all(n in data and data[n]['legalities']['commander'] == 'legal'
               and not set(data[n]['color_identity'])-set('UR') for n in incoming)
    assert all(n in main and not is_land(n, data) for n in outgoing)
    arms = [(i, o) for i in incoming for o in outgoing]
    budget = len(arms)*SCREEN + FINAL + FINALISTS*(FINAL-SCREEN)
    assert budget <= CAP
    return dict(incoming=incoming, top5=[dict(card=r['card'], wr=float(r['drawn_wr']),
                     n=int(r['drawn_n'])) for r in top],
                weak=[r['card'] for r in weak], promoted=promoted, outgoing=outgoing,
                deck=final, arms=arms, seed=SEED, screen=SCREEN, final=FINAL,
                finalists=FINALISTS, planned_attempts=budget, cap=CAP,
                selection_source='b3-randomswap-goldspan Drawn N>=20; fixed cards excluded',
                out_source='final N1000 lowest eligible Drawn plus all promoted cards')


def simulate(task):
    label, deck, start, end = task
    counts = {n: Counter() for n in set(deck) | {COMMANDER}}
    outcomes, wins, errors = Counter(), [], []
    for i in range(start, end):
        try:
            result = game(SEED+i, i % 4, pilot_class=TestboardPilot, deck=deck)
            record(result, deck, counts, outcomes, wins)
        except Exception as exc:
            outcomes['technical_abort'] += 1
            wins.append(None)
            errors.append(dict(seed=SEED+i, error=repr(exc)))
    return label, dict(counts=counts, outcomes=outcomes, wins=wins, errors=errors)


def merge(a, b):
    for name, counts in b['counts'].items():
        a['counts'].setdefault(name, {})
        a['counts'][name] = dict(Counter(a['counts'][name]) + Counter(counts))
    a['outcomes'] = dict(Counter(a['outcomes']) + Counter(b['outcomes']))
    a['wins'].extend(b['wins'])
    a['errors'].extend(b['errors'])


def write_state(path, obj):
    with gzip.open(path, 'wt', encoding='utf-8') as f:
        json.dump(obj, f, separators=(',', ':'), ensure_ascii=False)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--out', required=True, type=Path)
    parser.add_argument('--plan-only', action='store_true')
    parser.add_argument('--workers', type=int, default=4)
    args = parser.parse_args()
    cfg = plan()
    args.out.mkdir(parents=True, exist_ok=True)
    (args.out/'plan.json').write_text(json.dumps(cfg, indent=2, ensure_ascii=False)+'\n')
    if args.plan_only:
        print(json.dumps({k:v for k,v in cfg.items() if k not in ('deck','arms')}, indent=2))
        return
    from .preflight import check
    if not check()['ready']:
        raise SystemExit('Preflight failed')
    statepath = args.out/'state.json.gz'
    if statepath.exists():
        raise SystemExit('State exists; use a new output directory to avoid duplicate games')
    start = time.monotonic()
    decks = {'reference':cfg['deck']}
    for j, (i,o) in enumerate(cfg['arms']):
        deck = cfg['deck'].copy()
        deck[deck.index(o)] = i
        decks[str(j)] = deck
    arms = {}
    def execute(executor, tasks):
        futures = [executor.submit(simulate, t) for t in tasks]
        for future in as_completed(futures):
            label, result = future.result()
            if label in arms:
                merge(arms[label], result)
            else:
                arms[label] = result
    with ProcessPoolExecutor(max_workers=args.workers) as executor:
        execute(executor, [(k,d,0,FINAL if k=='reference' else SCREEN) for k,d in decks.items()])
        ref = arms['reference']['wins']
        screen = {str(j):paired(ref[:SCREEN], arms[str(j)]['wins']) for j in range(len(cfg['arms']))}
        # Screen by paired deck result. Drawn is the card ranking criterion, not a causal swap effect.
        chosen = sorted(screen, key=lambda k: (-(screen[k]['delta_pp'] if screen[k]['delta_pp'] is not None else -1000),
                                                int(k)))[:FINALISTS]
        write_state(statepath, dict(config=cfg, arms=arms, screen=screen, finalists=chosen, phase='screen'))
        print('Screen complete, finalists', chosen, flush=True)
        execute(executor, [(k,decks[k],SCREEN,FINAL) for k in chosen])
    confirmation = {k:paired(arms['reference']['wins'], arms[k]['wins']) for k in chosen}
    result = dict(config=cfg, arms=arms, screen=screen, finalists=chosen,
                  confirmation=confirmation, elapsed_seconds=time.monotonic()-start)
    write_state(statepath, result)
    with (args.out/'pairs.csv').open('w', newline='') as f:
        fields = ['incoming','outgoing','screen_pairs','screen_delta_pp','final_n','final_pairs',
                  'final_delta_pp','p_exact','finalist']
        w = csv.DictWriter(f, fieldnames=fields, lineterminator='\n')
        w.writeheader()
        for j,(i,o) in enumerate(cfg['arms']):
            k=str(j); c=confirmation.get(k,{})
            w.writerow(dict(incoming=i,outgoing=o,screen_pairs=screen[k]['pairs'],
                       screen_delta_pp=screen[k]['delta_pp'],final_n=FINAL if c else SCREEN,
                       final_pairs=c.get('pairs'),final_delta_pp=c.get('delta_pp'),
                       p_exact=c.get('p_exact'),finalist=bool(c)))
    outcomes = Counter()
    for arm in arms.values():
        outcomes.update(arm['outcomes'])
    summary = dict(planned=cfg['planned_attempts'],attempts=sum(outcomes.values()),
                   outcomes=outcomes,elapsed_seconds=result['elapsed_seconds'],
                   finalists=[dict(incoming=cfg['arms'][int(k)][0],outgoing=cfg['arms'][int(k)][1],
                                   **confirmation[k]) for k in chosen],
                   note='Screen-selected finalists reuse first 30 games; exploratory, no mainboard changes.')
    (args.out/'summary.json').write_text(json.dumps(summary,indent=2,ensure_ascii=False)+'\n')
    print(json.dumps(summary,indent=2,ensure_ascii=False),flush=True)


if __name__ == '__main__':
    main()
