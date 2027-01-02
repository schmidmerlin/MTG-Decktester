"""Render all card metrics and the complete bounded return-swap matrix."""
import argparse
import csv
import gzip
import json
import sys
from collections import Counter
from html import escape
from pathlib import Path

from .report import add_metric, category, METRICS
from .run_exploratory import oracle, composition
from .run_final import COMMANDER


def write_csv(path, rows):
    with path.open('w', newline='') as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]), lineterminator='\n')
        w.writeheader()
        w.writerows(rows)


def build(source, dest):
    dest.mkdir(parents=True, exist_ok=True)
    with gzip.open(source/'state.json.gz', 'rt') as f:
        state = json.load(f)
    cfg, arms = state['config'], state['arms']
    data = oracle()
    main = set(cfg['deck']) | {COMMANDER}
    merged, outcomes = {}, Counter()
    for arm in arms.values():
        outcomes.update(arm['outcomes'])
        for name, counts in arm['counts'].items():
            merged.setdefault(name, Counter()).update(counts)
    for name in cfg['incoming']:
        merged.setdefault(name, Counter())
    rows = []
    category_map = {'Land':'Land', 'Mana/Ramp':'Mana/Ramp', 'Interaktion/Schutz':'Interaction/Protection',
                    'Kreaturen':'Creature', 'Utility':'Utility', 'Commander':'Commander'}
    for name, counts in merged.items():
        row = dict(bracket='B3', card=name, origin='Main' if name in main else 'Testboard',
                   category=category_map[category(name, data[name])])
        for metric in METRICS:
            add_metric(row, metric, counts.get(metric+'_n', 0), counts.get(metric+'_wins', 0))
        row['tutor_draw_events'] = counts.get('tutor_events', 0)
        rows.append(row)
    for metric in ('drawn','played','t4'):
        for row in rows:
            row[metric+'_rank'] = (1+sum(r[metric+'_n'] >= 20 and r[metric+'_wr'] > row[metric+'_wr']
                for r in rows) if row[metric+'_n'] >= 20 else None)
    for row in rows:
        ranks = [row[m+'_rank'] for m in ('drawn','played','t4')]
        row['rank_sum'] = sum(ranks) if all(ranks) else None
    rows.sort(key=lambda r:(r['drawn_wr'] is None, -(r['drawn_wr'] or 0), r['card']))
    write_csv(dest/'cards.csv', rows)
    sources = [dict(bracket='B3',card=r['card'],origin=label,source=label,
                    n=r[m+'_n'],wr=r[m+'_wr']) for r in rows
               for m,label in [('drawn','Natural or fetch'),('tutored','Tutor to hand')] if r[m+'_n']]
    write_csv(dest/'sources.csv', sources)
    matrix = list(csv.DictReader((source/'pairs.csv').open()))
    write_csv(dest/'pairs.csv', matrix)
    summary = dict(report_title='Sarkhan · B3 · Return swaps',
                   metric_schema='tutor-draw-separate-board-played-v2',
                   valid=sum(outcomes[k] for k in ('win','loss','draw')),
                   attempts=sum(outcomes.values()), outcomes=dict(outcomes),
                   technical_limits=dict(round_limits=outcomes['limit'],technical_aborts=outcomes['technical_abort']),
                   planned=cfg['planned_attempts'], cap=cfg['cap'],
                   note='Card metrics pooled over compatible arms; seeds repeat across variants. Exploratory.')
    (dest/'summary.json').write_text(json.dumps(summary,indent=2,ensure_ascii=False)+'\n')
    (dest/'run.json').write_text(json.dumps(dict(config=cfg, finalists=state['finalists'],
                 confirmation=state['confirmation'],elapsed_seconds=state['elapsed_seconds'],
                 outcomes=outcomes),indent=2,ensure_ascii=False)+'\n')
    variants, comp = [], {}
    for key, arm in arms.items():
        deck = cfg['deck'].copy()
        if key != 'reference':
            incoming, outgoing = cfg['arms'][int(key)]
            deck[deck.index(outgoing)] = incoming
        valid_n = sum(arm['outcomes'].get(k, 0) for k in ('win','loss','draw'))
        wins = arm['outcomes'].get('win', 0)
        variants.append(dict(arm=key, swap=None if key == 'reference' else cfg['arms'][int(key)],
                             valid=valid_n, wins=wins, outcomes=arm['outcomes']))
        for kind, value in composition(deck, data).items():
            entry = comp.setdefault((kind, value), Counter())
            entry['n'] += valid_n
            entry['wins'] += wins
    (dest/'selection.json').write_text(json.dumps(variants, ensure_ascii=False, indent=2)+'\n')
    write_csv(dest/'composition.csv', [dict(bracket='B3',metric=kind,count=value,n=c['n'],
              wr=100*c['wins']/c['n'] if c['n'] else None) for (kind,value),c in sorted(comp.items())])
    ref = arms['reference']
    valid = sum(ref['outcomes'].get(k,0) for k in ('win','loss','draw'))
    lines = ['# Sarkhan B3 – Rückkehrkandidaten', '',
             f"4’740 Versuche, {summary['valid']} gültig, {outcomes['limit']} Rundenlimits, "
             f"{outcomes['technical_abort']} technische Abbrüche. Laufzeit {state['elapsed_seconds']:.1f} s.",
             f"Referenz N{valid}: {100*ref['outcomes'].get('win',0)/valid:.1f} % WR.",
             '', '112 Paare wurden mit N30 geprüft. Vier Arme wurden auf N300 erweitert. '
             'Die ersten 30 Spiele sind enthalten. Referenz und Sitzfolge sind gemeinsam. '
             'Das Screening und die Bestätigung verwenden teilweise dieselben Daten. '
             'Die p-Werte sind explorativ und nicht für die Auswahl aus 112 Paaren korrigiert.',
             '', '| IN | OUT | Δ gepaarte Deck-WR | Paare | p |',
             '|---|---|---:|---:|---:|']
    for k in state['finalists']:
        i,o=cfg['arms'][int(k)]
        c=state['confirmation'][k]
        lines.append(f"| {i} | {o} | {c['delta_pp']:+.2f} pp | {c['pairs']} | {c['p_exact']:.4f} |")
    lines += ['', 'Keine Änderung der Hauptliste. Die gemeinsame Kartentabelle enthält alle Karten '
              'und alle geeigneten Spiele dieser Kohorte. Wegen gleicher Seeds über viele Varianten '
              'sind die Beobachtungen korreliert. Karten-WR sind bedingte Quoten.',
              '', '## Nächste Schritte', '',
              '1. Bevorzugt Sequential Swaps mit frischen Seeds für Dragonspeaker Shaman und Vandalblast '
              'gegen Dragon Tempest, um den besten Austausch zu bestätigen.',
              '2. Ruby Medallion gegen Dragon Tempest bei Bedarf als dritten Kandidaten prüfen.']
    (dest/'analysis.md').write_text('\n'.join(lines)+'\n')
    sys.path.insert(0,str(Path(__file__).resolve().parents[2]/'tools'))
    from render_report_shell import render_run
    page=render_run(dest,'B3',title='Sarkhan · B3 · Rückkehr-Swaps',
                    description='N30 Screening und N300 für vier Finalisten. Gleiche Seeds über Varianten.')
    table = '<h2>Alle Swap-Paare</h2><p>Δ ist die gepaarte Deck-WR gegenüber der Referenz. '
    table += 'Die vier Finalisten enthalten das Screening.</p><table><thead><tr>'
    table += ''.join('<th tabindex="0">'+escape(h)+'</th>' for h in matrix[0])+'</tr></thead><tbody>'
    for row in matrix:
        table += '<tr>'+''.join('<td>'+escape(str(v))+'</td>' for v in row.values())+'</tr>'
    table += '</tbody></table><p><a href="pairs.csv">Paarmatrix als CSV</a></p>'
    page = page.replace('</body>',table+'</body>')
    (dest/'report.html').write_text(page)


if __name__ == '__main__':
    p=argparse.ArgumentParser()
    p.add_argument('--source',type=Path,required=True)
    p.add_argument('--dest',type=Path,required=True)
    a=p.parse_args()
    build(a.source,a.dest)
