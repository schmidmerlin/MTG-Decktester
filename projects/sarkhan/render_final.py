"""Render a fixed final-list run; keep failed attempts separate from valid games."""
import argparse
import csv
import json
import math
import subprocess
import sys
from collections import Counter
from pathlib import Path

from .audit import HERE
from .report import aggregate
from .run_final import load_final, COMMANDER, DECK_FILE
from .run_exploratory import oracle, composition
from .render_sequential import write_json


def build(raw, dest, seed, commit, recovered=None):
    games = {}
    aborts = []
    for path in [raw] + ([recovered] if recovered else []):
        for line in path.open():
            g = json.loads(line)
            if g['outcome'] == 'technical_abort':
                aborts.append({k:g.get(k) for k in ('seed','error')})
            else:
                games[g['seed']] = g
    assert set(games) == set(range(seed, seed+1000)), 'Incomplete seed coverage'
    deck = load_final()
    data = oracle()
    rows, outcomes = aggregate(games.values(), names=deck+[COMMANDER], oracle=data)
    dest.mkdir(parents=True, exist_ok=True)
    categories = {'Land':'Land', 'Mana/Ramp':'Mana/Ramp', 'Interaktion/Schutz':'Interaction/Protection',
                  'Kreaturen':'Creature', 'Utility':'Utility', 'Commander':'Commander'}
    for r in rows:
        r.update(bracket='B3', origin='Main', category=categories[r['category']])
    rows.sort(key=lambda r: (r['drawn_wr'] is None, -(r['drawn_wr'] or 0), r['card']))
    def csv_file(name, records):
        with (dest/name).open('w', newline='') as f:
            w=csv.DictWriter(f,fieldnames=list(records[0]))
            w.writeheader();w.writerows(records)
    csv_file('cards.csv', rows)
    sources = {}
    for g in games.values():
        seen=set()
        for e in g['events']:
            if e['event'] == 'access' and e.get('source_kind') in ('natural','fetch'):
                key=(e.get('card'),e['source_kind'],str(e.get('source','')))
            elif e['event'] == 'tutor_draw':
                key=(e.get('card'),'Tutor Draw',str(e.get('tutor','')))
            else:
                continue
            if key[0] in deck and key not in seen:
                seen.add(key)
                c=sources.setdefault(key,Counter())
                c['n']+=1;c['wins']+=g['outcome']=='win'
    csv_file('sources.csv',[dict(bracket='B3',card=n,origin=o,source=s,n=c['n'],
               wins=c['wins'],wr=100*c['wins']/c['n']) for (n,o,s),c in sorted(sources.items())])
    csv_file('composition.csv',[dict(bracket='B3',metric=k,count=v,n=1000,
             wr=100*outcomes['win']/1000) for k,v in composition(deck,data).items()])
    write_json(dest/'selection.json',dict(design='Fixed provisional list',deck=deck+[COMMANDER]))
    n=1000;rate=outcomes['win']/n;z=1.959963984540054
    center=(rate+z*z/(2*n))/(1+z*z/n)
    margin=z*math.sqrt(rate*(1-rate)/n+z*z/(4*n*n))/(1+z*z/n)
    summary=dict(report_title='Sarkhan · B3 · Final N1000',
                 description='Vorläufige Liste nach zehn sequenziellen Swaps. Frische Seeds.',
                 metric_schema='tutor-draw-separate-board-played-v2',
                 outcomes={'B3 '+k:v for k,v in outcomes.items()},valid=n,win_rate=rate*100,
                 wilson_95=[100*(center-margin),100*(center+margin)],
                 technical_limits=dict(round_limits=outcomes.get('limit',0),technical_aborts=len(aborts)))
    write_json(dest/'summary.json',summary)
    write_json(dest/'run.json',dict(base_commit=commit,seed_start=seed,seed_end=seed+999,
               seat='index modulo 4',valid=n,attempts=n+len(aborts),outcomes=outcomes,
               technical_aborts=aborts,deck_file=str(DECK_FILE.relative_to(HERE)),
               fix='Cascade declines Mana Drain and Swan Song; only failed seeds rerun.',
               bracket='B3',pilot='TestboardPilot'))
    (dest/'analysis.md').write_text(
        '# Sarkhan B3 – finales Deck N1000\n\n'
        f"{n} gültige Partien, {outcomes['win']} Siege, {outcomes['loss']} Niederlagen, "
        f"{outcomes['draw']} Remis, {outcomes['limit']} Rundenlimits. "
        f"Deck-WR {100*rate:.1f} %, 95%-Wilson {100*(center-margin):.1f}–{100*(center+margin):.1f} %.\n\n"
        f"{len(aborts)} technische Erstabbrüche durch Mana Drain bei Cascade. "
        'Der Pfad wurde korrigiert und die betroffenen Seeds erneut gespielt. '
        'Die gültigen Ergebnisse enthalten jeden Seed genau einmal.\n\n'
        'Die Seeds sind frisch gegenüber der sequenziellen Auswahl. Ein direkter gepaarter '
        'Vergleich mit der ursprünglichen Liste wurde in diesem Lauf nicht durchgeführt. '
        'Die Hauptliste bleibt unverändert.\n\n'
        '## Nächste Schritte\n'
        '1. Die schwächsten Drawn-Slots und ihre Spielsituationen prüfen.\n'
        '2. Bei Bedarf die finale Liste mit der ursprünglichen Liste auf denselben frischen Seeds vergleichen.\n')
    subprocess.run([sys.executable,'tools/render_report_shell.py','--run',str(dest),
                    '--bracket','B3','--out',str(dest/'report.html')],check=True)


if __name__ == '__main__':
    p=argparse.ArgumentParser()
    p.add_argument('--raw',type=Path,required=True)
    p.add_argument('--recovered',type=Path)
    p.add_argument('--dest',type=Path,required=True)
    p.add_argument('--seed',type=int,required=True)
    p.add_argument('--commit',required=True)
    a=p.parse_args()
    build(a.raw,a.dest,a.seed,a.commit,a.recovered)
