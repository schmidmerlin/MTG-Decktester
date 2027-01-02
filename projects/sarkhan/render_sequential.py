"""Build a complete report for a paired sequential run."""
import argparse
import csv
import json
from collections import Counter
from pathlib import Path

from .report import add_metric, category
from .run_exploratory import oracle, composition
from .run_swaps import METRICS


def write_json(path, value):
    path.write_text(json.dumps(value, indent=2, ensure_ascii=False) + '\n')


def write_csv(path, rows):
    with path.open('w', newline='') as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)


def build(source, dest, commit):
    dest.mkdir(parents=True, exist_ok=True)
    result = json.loads((source / 'result.json').read_text())
    arms = [json.loads(p.read_text()) for p in sorted(source.glob('arm_*.json'))]
    data = oracle()
    merged = {}
    outcomes = Counter()
    variants = []
    comps = {}
    for idx, arm in enumerate(arms):
        outcomes.update(arm['outcomes'])
        valid = sum(arm['outcomes'].get(k, 0) for k in ('win', 'loss', 'draw'))
        wins = arm['outcomes'].get('win', 0)
        variants.append(dict(arm=idx, deck=arm['config']['deck'], outcomes=arm['outcomes'],
                             valid=valid, wins=wins, wr=100*wins/valid if valid else None,
                             comparison=None if not idx else result['history'][idx-1]))
        for n, counts in arm['counts'].items():
            merged.setdefault(n, Counter()).update(counts)
        for kind, count in composition(arm['config']['deck'], data).items():
            v = comps.setdefault((kind, count), Counter())
            v['n'] += valid
            v['wins'] += wins
    main = set(arms[0]['config']['deck']) | {'Sarkhan, Soul Aflame'}
    rows = []
    for name, counts in merged.items():
        row = dict(bracket='B3', card=name, origin='Main' if name in main else 'Testboard',
                   category=category(name, data[name]))
        for m in METRICS:
            add_metric(row, m, counts.get(m+'_n', 0), counts.get(m+'_wins', 0))
        row['tutor_draw_events'] = counts.get('tutor_events', 0)
        rows.append(row)
    for m in ('drawn', 'played', 't4'):
        for row in rows:
            row[m+'_rank'] = (1 + sum(r[m+'_n'] >= 20 and r[m+'_wr'] > row[m+'_wr']
                                  for r in rows if r[m+'_wr'] is not None)
                             if row[m+'_n'] >= 20 else None)
    for row in rows:
        ranks = [row[m+'_rank'] for m in ('drawn', 'played', 't4')]
        row['rank_sum'] = sum(ranks) if all(ranks) else None
    rows.sort(key=lambda r: (r['drawn_wr'] is None, -(r['drawn_wr'] or 0), r['card']))
    write_csv(dest/'cards.csv', rows)
    sources = []
    for r in rows:
        for metric, label in (('drawn', 'Natural or fetch'), ('tutored', 'Tutor to hand')):
            if r[metric+'_n']:
                sources.append(dict(bracket='B3', card=r['card'], origin=label, source=label,
                                    n=r[metric+'_n'], wr=r[metric+'_wr']))
    write_csv(dest/'sources.csv', sources)
    write_csv(dest/'composition.csv', [dict(bracket='B3', metric=k, count=n, n=v['n'],
                                            wr=100*v['wins']/v['n'] if v['n'] else '')
                                      for (k, n), v in sorted(comps.items())])
    write_json(dest/'selection.json', variants)
    write_json(dest/'run.json', dict(base_commit=commit, n_per_arm=500, max_games=5000,
               seed_start=result['seed'], seed_end=result['seed']+499, seats='index modulo 4',
               bracket='B3', alpha=result['alpha'], stop=result['stop'], deck_hash=result['deck_hash'],
               games=result['games'], outcomes=outcomes, history=result['history'],
               note='Same seeds reused across arms. Card metrics are conditional and correlated.'))
    write_json(dest/'summary.json', dict(report_title='Sarkhan · B3 · Sequential N500',
               description='Neun Einzeltausche, gepaarte Seeds. Keine Änderung erfüllt die korrigierte Bestätigungsgrenze.',
               metric_schema='tutor-draw-separate-board-played-v2', outcomes={'B3 '+k:v for k,v in outcomes.items()},
               valid=sum(outcomes[k] for k in ('win','loss','draw')), attempts=result['games'],
               technical_limits={'round_limits':outcomes['limit'], 'technical_aborts':outcomes['technical_abort']},
               alpha=result['alpha'], stop=result['stop']))


if __name__ == '__main__':
    p = argparse.ArgumentParser()
    p.add_argument('--source', type=Path, required=True)
    p.add_argument('--dest', type=Path, required=True)
    p.add_argument('--commit', required=True)
    a = p.parse_args()
    build(a.source, a.dest, a.commit)
