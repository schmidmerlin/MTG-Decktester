"""Render the recorded N300 sample using the shared report shell. No simulations."""
import csv
import json
import math
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / 'tools'))
from render_report_shell import render_run

HERE = Path(__file__).parent

def interval(w, n):
    if not n:
        return '', '', ''
    p = w/n
    z = 1.959963984540054
    den = 1 + z*z/n
    mid = (p + z*z/(2*n))/den
    rad = z*math.sqrt(p*(1-p)/n + z*z/(4*n*n))/den
    return 100*p, max(0,100*(mid-rad)), min(100,100*(mid+rad))

def main():
    raw = json.loads((HERE/'n300-retest/results.json').read_text())
    cards = json.loads((HERE/'cards.json').read_text())
    with (HERE/'full_card_review.csv').open() as f:
        names = [r['card'] for r in csv.DictReader(f)]
    for bracket in ('B3','B4'):
        b = raw['brackets'][bracket]
        valid = [g for g in b['games'] if g['outcome'] in ('win','loss','draw')]
        wins = sum(g['outcome']=='win' for g in valid)
        run = HERE/'results'/('n300-retest-'+bracket.lower())
        run.mkdir(parents=True, exist_ok=True)
        rows = []
        for name in names:
            card = cards[name]
            typ = card['type_line'].split(' // ')[0]
            category = ('Commander' if name == 'Zurgo Stormrender' else
                        'Land' if 'Land' in typ else
                        'Interaction/Protection' if any(s in typ for s in ('Instant','Sorcery')) else
                        'Mana/Ramp' if name in ('Sol Ring','Arcane Signet','Talisman of Conviction',
                           'Talisman of Hierarchy',"Ashnod's Altar",'Phyrexian Altar','Warren Soultrader') else
                        'Creature' if 'Creature' in typ else 'Utility')
            c = b['cards'][name]
            row = dict(bracket=bracket, card=name, origin='Main', category=category, drawn_rank='', played_rank='', t4_rank='')
            metrics = {'overall':(len(valid),wins), 'drawn':(c.get('drawn',0),c.get('drawn_wins',0)),
                       'tutored':(0,0), 'played':(c.get('played',0),c.get('played_wins',0)),
                       't4':(c.get('t4_access',0),c.get('t4_wins',0))}
            for m,(n,w) in metrics.items():
                wr,lo,hi = interval(w,n)
                row.update({m+'_n':n,m+'_wins':w,m+'_wr':wr,m+'_lo':lo,m+'_hi':hi})
            rows.append(row)
        for metric in ('drawn','played','t4'):
            eligible = sorted((r for r in rows if r[metric+'_n'] >= 20 and
                               not (metric in ('drawn','t4') and r['category']=='Commander')),
                              key=lambda r: -r[metric+'_wr'])
            last = None
            for i,r in enumerate(eligible, 1):
                if r[metric+'_wr'] != last:
                    rank = i
                r[metric+'_rank'] = rank
                last = r[metric+'_wr']
        for r in rows:
            ranks = [r.get(m+'_rank') for m in ('drawn','played','t4')]
            r['rank_sum'] = sum(ranks) if all(isinstance(x, int) for x in ranks) else ''
        fields = list(dict.fromkeys(k for r in rows for k in r))
        with (run/'cards.csv').open('w', newline='', encoding='utf8') as f:
            w=csv.DictWriter(f,fieldnames=fields,lineterminator='\n');w.writeheader();w.writerows(rows)
        summary = {'report_title':'Zurgo · '+bracket+' · N300 retest',
                   'description':f'{len(valid)} abgeschlossene Spiele, {wins} Siege. Drawn und T4 verwenden den gespeicherten Zugriff inklusive Tutorzugriff. Technische Fälle ausgeschlossen. Commander ohne Drawn-/T4-Rang. Mindest-N 20 für Ränge.',
                   'technical_limits':sum(g['outcome'] not in ('win','loss','draw') for g in b['games']), 'outcomes':{bracket:b['outcomes']}, 'completed':len(valid), 'wins':wins,
                   'overall_wr':interval(wins,len(valid))[0]}
        modes = b.get('windcrag_cast_modes', {})
        summary['windcrag_cast_modes'] = modes
        summary['description'] += (' Windcrag Siege: recorded cast attempts in completed games, '
            + ', '.join(f'{mode} {n}' for mode,n in sorted(modes.items()))
            + '. Previous N300 remains separate. Pilot and opponents unchanged.')
        (run/'summary.json').write_text(json.dumps(summary,ensure_ascii=False,indent=2))
        (run/'run.json').write_text(json.dumps(raw['configuration'],ensure_ascii=False,indent=2))
        (run/'analysis.md').write_text('# Zurgo N300 retest '+bracket+'\n\n'+summary['description']+
          '\n\nZugriff ist ein Ersatzmass für natürlichen Draw. Tutorzugriffe sind nicht getrennt. Gespielt umfasst protokollierte Zauber und Landereignisse. Bei Fetchländern wird das gesuchte Land erfasst. Die Kommandozone zählt nicht als Zugriff. Die Werte beschreiben Zusammenhänge.\n')
        (run/'sources.csv').write_text('bracket,card,origin,source,n,wr\n')
        (run/'composition.csv').write_text('bracket,metric,count,n,wr\n')
        (run/'selection.json').write_text(json.dumps({'type':'fixed deck', 'reference':'projects/zurgo/deck.txt'}))
        page = render_run(run,bracket).replace(
            'Drawn includes opening and natural extra draws. T4 is natural access by turn 4.',
            'Drawn and T4 use recorded access, including tutors. Tutor metrics were not recorded. Blank values indicate unavailable data.')
        (run/'report.html').write_text(page,encoding='utf8')

if __name__ == '__main__':
    main()
