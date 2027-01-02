"""Render progressive swaps with reused reference arms explicitly identified."""
import argparse
import csv
import html
import json
import shutil
import subprocess
import sys
import tempfile
from collections import Counter
from pathlib import Path

from .audit import HERE
from .render_sequential import build, write_json
from .run_sequential import paired
from .report import add_metric, category
from .run_exploratory import oracle
from .run_swaps import METRICS


def render(source, dest, commit):
    result = json.loads((source/'result.json').read_text())
    prior = HERE/'results/b3-sequential-n500-20270102'
    with tempfile.TemporaryDirectory() as tmp:
        tmp = Path(tmp)
        shutil.copy(prior/'arm_00.json', tmp/'arm_000.json')
        shutil.copy(prior/'arm_01.json', tmp/'arm_001.json')
        arms = [json.loads((tmp/'arm_000.json').read_text()),
                json.loads((tmp/'arm_001.json').read_text())]
        for j, path in enumerate(sorted(source.glob('arm_*.json')), 2):
            shutil.copy(path, tmp/f'arm_{j:03}.json')
            arms.append(json.loads(path.read_text()))
        converted = dict(result, games=500*len(arms), alpha=None,
                         history=result['history'])
        write_json(tmp/'result.json', converted)
        build(tmp, dest, commit)

    # Retain unplayed testboard cards in the combined table with empty rates.
    pool = json.loads((HERE/'results/b3-randomswap-goldspan-20270102/state.json').read_text())['config']['incoming']
    cards = dest/'cards.csv'
    with cards.open(newline='') as f:
        reader = csv.DictReader(f)
        fields = reader.fieldnames
        rows = list(reader)
    names = {row['card'] for row in rows}
    data = oracle()
    for name in pool:
        if name in names:
            continue
        row = dict(bracket='B3', card=name, origin='Testboard', category=category(name, data[name]))
        for metric in METRICS:
            add_metric(row, metric, 0, 0)
        row.update(tutor_draw_events=0, drawn_rank=None, played_rank=None, t4_rank=None, rank_sum=None)
        rows.append(row)
    with cards.open('w', newline='') as f:
        writer = csv.DictWriter(f, fieldnames=fields)
        writer.writeheader()
        writer.writerows(rows)

    history = result['history']
    last = max(i for i, x in enumerate(history, 1) if x['advanced'])
    reference, final = arms[0], arms[last]
    comparison = paired(reference['wins'], final['wins'])
    outcomes = Counter()
    for arm in arms[2:]:
        outcomes.update(arm['outcomes'])
    summary = json.loads((dest/'summary.json').read_text())
    summary.update(report_title='Sarkhan · B3 · Progressive N500',
                   description='Zehn neue N500-Arme. Jeder positive Tausch wird vorläufig übernommen. Referenz und erster Swap stammen aus dem vorigen Lauf.')
    write_json(dest/'summary.json', summary)
    run = json.loads((dest/'run.json').read_text())
    run.update(additional_attempts=result['additional_attempts'], reused_attempts=1000,
               reported_attempts=500*len(arms), budget=result['budget'],
               new_outcomes=dict(outcomes), advancement='positive paired deck WR difference',
               final_comparison=comparison, reference_outcomes=reference['outcomes'],
               final_outcomes=final['outcomes'])
    write_json(dest/'run.json', run)
    (dest/'provisional_deck.md').write_text(''.join(f'{count} {n}\n' for n, count in Counter(result['deck']).items())
                                           +'\n1 Sarkhan, Soul Aflame\n')
    old = json.loads((HERE/'results/b3-randomswap-goldspan-20270102/state.json').read_text())
    board = [n for n in old['config']['incoming'] if n not in result['deck']]
    board += [x['outgoing'] for x in history if x['advanced'] and x['outgoing'] not in board]
    (dest/'provisional_testboard.md').write_text(''.join(n+'\n' for n in board))
    valid = lambda a: sum(a['outcomes'].get(k, 0) for k in ('win','loss','draw'))
    rate = lambda a: 100*a['outcomes'].get('win', 0)/valid(a)
    lines = ['# Sarkhan B3 – progressive N500-Swaps', '',
             f"{result['additional_attempts']:,} neue Versuche; {sum(outcomes[k] for k in ('win','loss','draw'))} gültig, "
             f"{outcomes['limit']} Rundenlimits, {outcomes['technical_abort']} technische Abbrüche.",
             'Referenz und erster Swap wurden aus dem vorherigen Lauf wiederverwendet.',
             '', f"Referenz {rate(reference):.1f} %, letzte vorläufige Liste {rate(final):.1f} %. "
             f"Gepaarte Differenz {comparison['delta_pp']:+.2f} Prozentpunkte bei {comparison['pairs']} gültigen Paaren.",
             '', '| Schritt | IN | OUT | Δ Deck-WR | N gepaart | Übernommen |',
             '|---:|---|---|---:|---:|---|']
    for i, x in enumerate(history, 1):
        c = x['comparison']
        lines.append(f"| {i} | {x['incoming']} | {x['outgoing']} | {c['delta_pp']:+.2f} pp | {c['pairs']} | {'Ja' if x['advanced'] else 'Nein'} |")
    lines += ['', '## Einordnung',
              'Die Auswahl folgt der vorherigen Drawn-WR. Jeder übernommene Swap baut auf der zuletzt verbesserten Liste auf. Positive gepaarte Deck-WR reicht für den vorläufigen Fortschritt. Die p-Werte dienen der Beschreibung.',
              'Alle Arme verwenden dieselben Seeds und Sitze. Die Ergebnisse sind durch die adaptive Auswahl korreliert und können überangepasst sein. Die finale Liste benötigt eine unabhängige Prüfung auf frischen Seeds. Sie ist noch nicht als Hauptliste bestätigt.',
              'Das Budget ist ausgeschöpft. Nach dem letzten negativen Vergleich sind weitere Out-Slots offen.',
              '', '## Nächste Schritte',
              '1. Drakuseth gegen Talisman of Creativity als nächsten Slot prüfen, sofern weiteres Budget freigegeben wird.',
              '2. Die vorläufige Gesamtliste unabhängig gegen die ursprüngliche Liste testen.',
              '3. Vor einer Änderung der Hauptliste die bestätigten Änderungen abstimmen.']
    (dest/'analysis.md').write_text('\n'.join(lines)+'\n')
    subprocess.run([sys.executable, 'tools/render_report_shell.py', '--run', str(dest),
                    '--bracket', 'B3', '--out', str(dest/'report.html')], check=True)
    page = (dest/'report.html').read_text()
    table = '<h2>Sequenzielle Swaps</h2><p>Positive gepaarte WR-Differenz führt zur vorläufigen Übernahme.</p><table><thead><tr><th>IN</th><th>OUT</th><th>Δ WR</th><th>Übernommen</th></tr></thead><tbody>'
    for x in history:
        values = (x['incoming'], x['outgoing'], f"{x['comparison']['delta_pp']:+.2f} pp",
                  'Ja' if x['advanced'] else 'Nein')
        table += '<tr>'+''.join('<td>'+html.escape(str(v))+'</td>' for v in values)+'</tr>'
    table += '</tbody></table><p><a href="provisional_deck.md">Vorläufige Liste</a> · <a href="provisional_testboard.md">Testboard</a></p>'
    (dest/'report.html').write_text(page.replace('<!-- END:comparison -->', table+'<!-- END:comparison -->'))
    for path in dest.glob('*.csv'):
        path.write_bytes(path.read_bytes().replace(b'\r\n', b'\n'))


if __name__ == '__main__':
    p = argparse.ArgumentParser()
    p.add_argument('--source', type=Path, required=True)
    p.add_argument('--dest', type=Path, required=True)
    p.add_argument('--commit', required=True)
    a = p.parse_args()
    render(a.source, a.dest, a.commit)
