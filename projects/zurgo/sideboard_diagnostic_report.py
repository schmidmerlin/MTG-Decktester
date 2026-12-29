"""Build a compact diagnostic report from run_sideboard's JSONL evidence."""
import argparse
from collections import Counter
import csv
import html
import json
from pathlib import Path

from .sideboard_preflight import load_pool


def build(source, destination):
    source, destination = Path(source), Path(destination)
    destination.mkdir(parents=True, exist_ok=True)
    _, board, _, _ = load_pool()
    counts = {(b, n): Counter() for b in ('B3', 'B4') for n in board}
    outcomes, games = Counter(), []
    for line in (source / 'games.jsonl').read_text().splitlines():
        g = json.loads(line)
        b, result = g['bracket'], g['result']
        outcomes[b, result['outcome']] += 1
        games.append({k: g[k] for k in ('bracket', 'variant', 'seed')} |
                     {k: result[k] for k in ('seat', 'outcome', 'round', 'reason')})
        for event in result['events']:
            card = event.get('card')
            name = card.rsplit('#', 1)[0] if isinstance(card, str) else None
            kind = event['event']
            if (b, name) in counts and kind in ('access', 'cast', 'land'):
                counts[b, name][kind] += 1
            if (b, name) in counts and kind == 'resolution' and event.get('success'):
                counts[b, name]['resolved'] += 1
            ability = event.get('ability', '')
            if kind == 'trigger_resolved':
                for n in board:
                    if ability == n or ability.startswith(n + ' '):
                        counts[b, n]['trigger_resolved'] += 1
    rows = []
    for n in board:
        row = {'card': n}
        for b in ('B3', 'B4'):
            for k in ('access', 'cast', 'resolved', 'land', 'trigger_resolved'):
                row[b + '_' + k] = counts[b, n][k]
        rows.append(row)
    with (destination / 'diagnostic_cards.csv').open('w', newline='', encoding='utf8') as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)
    with (destination / 'games.csv').open('w', newline='', encoding='utf8') as f:
        writer = csv.DictWriter(f, fieldnames=list(games[0]))
        writer.writeheader()
        writer.writerows(games)
    (destination / 'diagnostic_validation.json').write_text(json.dumps({
        'kind': 'sideboard-behaviour-diagnostic', 'cards': len(rows), 'games': len(games)
    }, indent=2) + '\n')
    columns = list(rows[0])
    header = ''.join('<th><button onclick="sortBy(' + str(i) + ')">' + html.escape(c) + '</button></th>'
                     for i, c in enumerate(columns))
    body = ''.join('<tr>' + ''.join('<td>' + html.escape(str(r[c])) + '</td>' for c in columns) + '</tr>' for r in rows)
    result_text = ' · '.join(f'{b} {o}: {v}' for (b, o), v in sorted(outcomes.items()))
    page = """<!doctype html><html lang="de"><meta charset="utf-8"><title>Zurgo Sideboard Diagnose</title>
<style>body{font:16px system-ui;margin:2rem;color:#20252a}table{border-collapse:collapse}td,th{padding:.4rem;border-bottom:1px solid #ddd;text-align:right}td:first-child{text-align:left}button{cursor:pointer}th{background:#e5e9ed}</style>
<h1>Zurgo Sideboard Diagnose</h1><p>OUTCOMES</p>
<p>Gezielte Diagnose mit acht Varianten. Zugriff umfasst auch Tutor- und andere Zugriffe.
Zähler sind Ereignisse, keine unabhängigen Spiele. Die abstrakten Gegner liefern keine
identifizierten Bibliotheken, Suchvorgänge oder Zauberfarben. Die entsprechenden Fähigkeiten
sind nur in gezielten Tests belegt. Keine belastbare Kartenrangfolge.</p>
<p><a href="diagnostic_cards.csv">Karten CSV</a> · <a href="games.csv">Partien CSV</a></p>
<table><thead><tr>HEADER</tr></thead><tbody>BODY</tbody></table>
<script>let last=-1,dir=1;function sortBy(i){dir=last===i?-dir:1;last=i;let t=document.querySelector('tbody');let rows=[...t.rows];rows.sort((a,b)=>{let x=a.cells[i].textContent,y=b.cells[i].textContent;return dir*(i?Number(x)-Number(y):x.localeCompare(y))});rows.forEach(r=>t.appendChild(r))}</script></html>"""
    (destination / 'report.html').write_text(page.replace('OUTCOMES', html.escape(result_text))
        .replace('HEADER', header).replace('BODY', body), encoding='utf8')


if __name__ == '__main__':
    p = argparse.ArgumentParser()
    p.add_argument('source')
    p.add_argument('destination')
    a = p.parse_args()
    build(a.source, a.destination)
