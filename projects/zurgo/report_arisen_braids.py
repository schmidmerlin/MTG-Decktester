"""Report all observed cards in the random-cut Braids screening."""
import csv
import gzip
import json
from collections import Counter, defaultdict
from pathlib import Path
import sys
from .build_standard_reports import interval
from .review_adapter import submitted
from .sideboard_preflight import load_pool
from .run_b3_presence import is_land
from .run_arisen_braids import ROOT, CARD, VALID
sys.path.insert(0, str(ROOT/'tools'))
from render_report_shell import render_run


def write_csv(path, rows, fields):
    with path.open('w', newline='', encoding='utf8') as f:
        writer = csv.DictWriter(f, fieldnames=fields, lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


def main(folder):
    m = json.loads((folder/'manifest.json').read_text())
    with gzip.open(folder/'games.jsonl.gz', 'rt') as f:
        raw = [json.loads(line) for line in f]
    games = [g for g in raw if g['outcome'] in VALID]
    assert len(games) == 300
    data, _ = submitted()
    data.update(load_pool()[3])
    names = list(dict.fromkeys(['Zurgo Stormrender', *m['deck'], CARD]))
    metrics = defaultdict(Counter)
    sources = defaultdict(Counter)
    for g in games:
        win = int(g['outcome'] == 'win')
        present = (set(m['deck']) - {g['cut']}) | {CARD, 'Zurgo Stormrender'}
        for name in present:
            metrics[name]['overall_n'] += 1
            metrics[name]['overall_wins'] += win
        for metric in ('drawn', 'played', 't4', 'tutored'):
            for name in set(g.get(metric, [])) & present:
                metrics[name][metric+'_n'] += 1
                metrics[name][metric+'_wins'] += win
        for name, tutor in {(x['card'], x['source']) for x in g.get('tutor_access', [])}:
            sources[name, tutor]['n'] += 1
            sources[name, tutor]['wins'] += win
    rows = []
    for name in names:
        typ = data[name]['type_line'].split(' // ')[0]
        category = ('Commander' if name == 'Zurgo Stormrender' else 'Land' if is_land(name, data)
                    else 'Creature' if 'Creature' in typ else 'Interaction/Protection'
                    if 'Instant' in typ or 'Sorcery' in typ else 'Utility')
        row = dict(bracket='B4', card=name, origin='Sideboard' if name == CARD else 'Main',
                   category=category, drawn_rank='', played_rank='', t4_rank='', rank_sum='')
        for metric in ('overall', 'drawn', 'played', 't4', 'tutored'):
            n, wins = metrics[name][metric+'_n'], metrics[name][metric+'_wins']
            wr, lo, hi = interval(wins, n)
            row.update({metric+'_n': n, metric+'_wins': wins, metric+'_wr': wr,
                        metric+'_lo': lo, metric+'_hi': hi})
        rows.append(row)
    for metric in ('drawn', 'played', 't4'):
        ranked = sorted((r for r in rows if r[metric+'_n'] >= 20), key=lambda r: -r[metric+'_wr'])
        previous = None
        for i, row in enumerate(ranked, 1):
            if row[metric+'_wr'] != previous:
                rank = i
                previous = row[metric+'_wr']
            row[metric+'_rank'] = rank
    for row in rows:
        ranks = [row[k+'_rank'] for k in ('drawn', 'played', 't4')]
        if all(isinstance(x, int) for x in ranks):
            row['rank_sum'] = sum(ranks)
    fields = list(rows[0])
    write_csv(folder/'cards.csv', rows, fields)
    write_csv(folder/'sources.csv', [dict(bracket='B4', card=n, origin='Sideboard' if n == CARD else 'Main',
               source=t, n=c['n'], wr=100*c['wins']/c['n']) for (n,t),c in sorted(sources.items())],
              ['bracket','card','origin','source','n','wr'])
    write_csv(folder/'composition.csv', [dict(bracket='B4', metric='lands', count=36,
              n=len(games), wr=100*sum(g['outcome']=='win' for g in games)/len(games))],
              ['bracket','metric','count','n','wr'])
    wins = sum(g['outcome']=='win' for g in games)
    wr, lo, hi = interval(wins, len(games))
    actions = sum((Counter(g['actions']) for g in games), Counter())
    summary = dict(report_title='Zurgo B4 · Braids screening N300', completed=len(games),
                   wins=wins, overall_wr=wr, overall_lo=lo, overall_hi=hi,
                   outcomes=dict(Counter(g['outcome'] for g in raw)),
                   technical_limits=len(raw)-len(games), actions=dict(actions),
                   description='Single Braids inclusion with balanced random eligible nonland cuts. No fixed swap pair.')
    (folder/'summary.json').write_text(json.dumps(summary, indent=2, ensure_ascii=False)+'\n')
    (folder/'selection.json').write_text(json.dumps(dict(type='random nonland cuts',
        protected=m['protected'], cuts=m['cuts'][:len(raw)]), indent=2, ensure_ascii=False)+'\n')
    braid = next(r for r in rows if r['card'] == CARD)
    lines = ['# Zurgo B4 · Braids N300', '',
             f'{wins}/{len(games)} Siege, {wr:.1f}% WR (Wilson 95% {lo:.1f}–{hi:.1f}%).',
             'Ein Nichtland pro Partie zufällig aus dem zulässigen Pool entfernt. Top 20 Drawn, Gamble und Teferi’s Protection geschützt.',
             'Die historische feste Liste hatte 89/300 Siege. Unterschiedliche Seeds und wechselnde Cuts verhindern eine isolierte Effektmessung.',
             '', '| Braids | Siege / N | WR |', '|---|---:|---:|']
    for metric in ('drawn','played','t4'):
        lines.append(f"| {metric} | {braid[metric+'_wins']}/{braid[metric+'_n']} | {braid[metric+'_wr']:.1f}% |")
    lines += ['', f"Opfer: {actions['arisen_braids_sacrifice']}; gegnerische Opfer: {actions['arisen_braids_opponent_sacrifice']}; Karten-/Lebensverlust-Auslösungen: {actions['arisen_braids_payoff']}.",
              '', 'Zufällige Cuts, Spielauswahl und geringe Karten-N begrenzen die Aussagekraft. Gegnerentscheidungen und Permanents sind modelliert. Drawn/T4 inklusive Fetch, Tutorzugriff separat.']
    (folder/'analysis.md').write_text('\n'.join(lines)+'\n')
    (folder/'report.html').write_text(render_run(folder, 'B4', 'Zurgo B4 · Braids screening N300'))
    print(json.dumps(dict(summary=summary, braids=braid), ensure_ascii=False))


if __name__ == '__main__':
    main(Path(sys.argv[1]))
