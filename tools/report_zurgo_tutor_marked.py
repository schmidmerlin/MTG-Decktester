"""Aggregate the recorded marked-cut tutor run. Never simulates games."""
import argparse
from collections import Counter, defaultdict
import csv
import gzip
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from projects.zurgo.report_gc_finalists import wilson
from projects.zurgo.run_land_shortlist import BASE

VALID = {'win', 'loss', 'draw'}
METRICS = ('drawn', 'played', 't4', 'tutored')


def write_csv(path, rows, fields):
    with path.open('w', newline='', encoding='utf8') as f:
        w = csv.DictWriter(f, fieldnames=fields, lineterminator="\n")
        w.writeheader()
        w.writerows(rows)


def rate(w, n):
    return 100*w/n if n else ''


def main():
    p = argparse.ArgumentParser()
    p.add_argument('folder', type=Path)
    a = p.parse_args()
    folder = a.folder
    manifest = json.loads((folder/'manifest.json').read_text())
    deck = set(json.loads(BASE.read_text())['maindeck']) | {'Zurgo Stormrender'}
    cards = defaultdict(lambda: defaultdict(Counter))
    targets = defaultdict(lambda: defaultdict(Counter))
    arms, cuts, outcomes = [], [], Counter()
    for tutor in manifest['tutors']:
        arm, cut_stats = Counter(), defaultdict(Counter)
        with gzip.open(folder/'games'/(tutor.replace(' ', '_')+'.jsonl.gz'), 'rt', encoding='utf8') as f:
            for line in f:
                r = json.loads(line)
                outcomes[r['outcome']] += 1
                arm['attempts'] += 1
                if r['outcome'] not in VALID:
                    continue
                # The engine emits hand access before search for hand tutors.
                # The original raw rows therefore need this deterministic correction.
                if tutor not in ('Vampiric Tutor', 'Enlightened Tutor', 'Imperial Seal'):
                    r['target_access'] = sorted(set(r.get('target_access', [])) | set(r.get('searches', [])))
                win = int(r['outcome'] == 'win')
                arm.update(valid=1, wins=win)
                cut_stats[r['cut']].update(n=1, wins=win)
                present = (deck - {r['cut']}) | {tutor}
                for card in present:
                    cards[card]['overall'].update(n=1, wins=win)
                for metric in METRICS:
                    for card in set(r.get(metric, [])) & present:
                        cards[card][metric].update(n=1, wins=win)
                        if card == tutor:
                            arm[metric+'_n'] += 1
                            arm[metric+'_wins'] += win
                for phase, key in [('searched','searches'), ('accessed','target_access'), ('played','target_played')]:
                    names = set(r.get(key, []))
                    arm[phase+'_games'] += bool(names)
                    for card in names:
                        targets[(tutor,card)][phase].update(n=1, wins=win)
                for card in set(r.get('target_access', [])):
                    if card in r.get('target_played', []):
                        targets[(tutor,card)]['access_then_play'].update(n=1, wins=win)
        row = dict(tutor=tutor, **arm)
        row['deck_wr'] = rate(arm['wins'], arm['valid'])
        for m in METRICS:
            row[m+'_wr'] = rate(arm[m+'_wins'], arm[m+'_n'])
        arms.append(row)
        cuts.extend(dict(tutor=tutor, cut=cut, **s) for cut,s in sorted(cut_stats.items()))
    target_rows = []
    for (tutor,card), values in targets.items():
        row = dict(tutor=tutor, target=card)
        for phase in ('searched','accessed','played','access_then_play'):
            s = values[phase]
            row.update({phase+'_n':s['n'], phase+'_wins':s['wins'], phase+'_wr':rate(s['wins'],s['n'])})
        target_rows.append(row)
    target_rows.sort(key=lambda r:(r['tutor'],-r['searched_n'],r['target']))
    card_rows = []
    for card, values in sorted(cards.items()):
        row = dict(card=card)
        for metric in ('overall', *METRICS):
            s = values[metric]
            lo,hi = wilson(s['wins'],s['n']) if s['n'] else ('','')
            row.update({metric+'_n':s['n'],metric+'_wins':s['wins'],metric+'_wr':rate(s['wins'],s['n']),
                        metric+'_lo':lo,metric+'_hi':hi})
        card_rows.append(row)
    def save(name, rows):
        fields = list(dict.fromkeys(k for r in rows for k in r))
        if rows:
            write_csv(folder/name, rows, fields)
    save('tutors.csv',arms)
    save('targets.csv',target_rows)
    save('cards.csv',card_rows)
    save('cuts.csv',cuts)
    summary = dict(outcomes=dict(outcomes), technical_limits=outcomes['limit']+outcomes['technical_limit'],
                   errors=outcomes['error'], tutors=arms, target_rows=len(target_rows),
                   notes=['Per-game counts, not number of repeated searches.',
                          'Target played means the selected instance was cast, played or put onto the battlefield after search.',
                          'Target WR is conditional on selection, not causal. T4 stopping creates unequal arm sizes.',
                          'No independent baseline; different cuts and variable sample sizes prevent causal deck WR comparisons.'])
    (folder/'summary.json').write_text(json.dumps(summary,indent=2,ensure_ascii=False)+'\n')
    (folder/'selection.json').write_text(json.dumps(
        {k:manifest[k] for k in ('tutors','cuts','deck_sha256','seed','target_t4')},
        indent=2,ensure_ascii=False)+'\n')
    lines = ['# Zurgo B4 – Tutorprüfung gegen markierte Cuts','',
             'Ein Tutor ersetzt pro Partie eine der acht markierten Nichtlandkarten. '
             'Gleicher Seed- und balancierter Cut-Plan je Tutor. Ziel sind mindestens 50 natürliche T4-Zugriffe je Tutor.',
             '', '| Tutor | T4 | Drawn | Played | Suchen | Ziele ausgespielt |',
             '|---|---:|---:|---:|---:|---:|']
    for r in arms:
        def fmt(m):
            return f"{r.get(m+'_wins',0)}/{r.get(m+'_n',0)} ({r.get(m+'_wr','')}%)"
        lines.append(f"| {r['tutor']} | {fmt('t4')} | {fmt('drawn')} | {fmt('played')} | {r.get('searched_games',0)} | {r.get('played_games',0)} |")
    lines += ['', 'Alle Zielkarten und deren bedingte Siegquoten stehen in targets.csv. '
              'cards.csv enthält alle Karten über alle gültigen Partien, jeweils nur wenn sie im Deck waren. '
              'Die Rohdaten bewahren Suchziele und nachfolgende Plays. '
              'Die WR ist durch Spielsituation und Pilotentscheidungen selektiert. '
              'Unterschiedliche Stichproben und fehlende unabhängige Referenz begrenzen Deckvergleiche.',
              '', 'Technische und andere Ausgänge '+str(dict(outcomes))+'.']
    (folder/'analysis.md').write_text('\n'.join(lines)+'\n')


if __name__ == '__main__':
    main()
