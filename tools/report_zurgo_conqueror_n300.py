"""Report the recorded Charismatic Conqueror N300 run without simulating games."""
import argparse
from collections import Counter
import csv
import gzip
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT/'tools')]
from projects.zurgo.review_adapter import submitted
from projects.zurgo.run_land_shortlist import BASE
from projects.zurgo.sideboard_preflight import load_pool
from projects.zurgo.run_gc_explore import POOL
from projects.zurgo.run_b3_presence import is_land
from report_zurgo_n700 import interval
from render_report_shell import render_run
from report_zurgo_land_shortlist import table


def main():
    p = argparse.ArgumentParser()
    p.add_argument('--run', type=Path, required=True)
    run = p.parse_args().run
    assert (run/'complete.json').exists()
    with gzip.open(run/'games.jsonl.gz', 'rt') as f:
        games = sorted((json.loads(l) for l in f), key=lambda g: g['index'])
    assert 300 <= len(games) <= 320 and [g['index'] for g in games] == list(range(len(games)))
    assert sum(g['outcome'] in ('win','loss','draw') for g in games) == 300
    data, zones = submitted()
    data.update(load_pool()[3])
    data.update(json.loads(POOL.joinpath("oracle.json").read_text()))
    deck = json.loads(BASE.read_text())['maindeck']
    names = list(dict.fromkeys(zones['Commander'] + deck))
    stats = {n: {m: Counter() for m in ('overall','drawn','played','t4','tutored')} for n in names}
    outcomes, conqueror = Counter(), Counter()
    for g in games:
        outcomes[g['outcome']] += 1
        if g['outcome'] not in ('win','loss','draw'):
            continue
        conqueror.update(g.get('conqueror', {}))
        win = int(g['outcome'] == 'win')
        for n in names:
            stats[n]['overall'].update(n=1,wins=win)
        for m in ('drawn','played','t4','tutored'):
            for n in set(g.get(m, ())) & set(names):
                if n == 'Zurgo Stormrender' and m in ('drawn','t4'):
                    continue
                stats[n][m].update(n=1,wins=win)
    cards = []
    for n in names:
        typ = data[n]['type_line'].split(' // ')[0]
        cat = ('Commander' if n == 'Zurgo Stormrender' else 'Land' if is_land(n,data) else
               'Mana/Ramp' if n in ('Sol Ring','Arcane Signet','Dark Ritual','Talisman of Conviction',
                                     'Talisman of Hierarchy') else
               'Interaction/Protection' if any(t in typ for t in ('Instant','Sorcery')) else
               'Creature' if 'Creature' in typ else 'Utility')
        row = dict(bracket='B4',card=n,origin='Main',category=cat)
        for m,c in stats[n].items():
            wr,lo,hi = interval(c['wins'],c['n'])
            row.update({m+'_n':c['n'],m+'_wins':c['wins'],m+'_wr':wr,m+'_lo':lo,m+'_hi':hi})
        cards.append(row)
    for m in ('drawn','played','t4'):
        ranked=sorted((r for r in cards if r[m+'_n'] >= 20),key=lambda r:-r[m+'_wr'])
        last=None
        for i,r in enumerate(ranked,1):
            if r[m+'_wr'] != last:
                rank,last=i,r[m+'_wr']
            r[m+'_rank']=rank
    for r in cards:
        ranks=[r.setdefault(m+'_rank','') for m in ('drawn','played','t4')]
        r['rank_sum']=sum(ranks) if all(isinstance(x,int) for x in ranks) else ''
    cards.sort(key=lambda r:(r['rank_sum']=='',r['rank_sum'] or 9999,r['card']))
    table(run/'cards.csv',cards)
    (run/'sources.csv').write_text('bracket,card,origin,source,n,wr\n')
    (run/'composition.csv').write_text('bracket,metric,count,n,wr\n')
    (run/'selection.json').write_text(json.dumps(dict(attempts=len(games),bracket='B4'),indent=2)+'\n')
    summary=dict(report_title='Zurgo B4 · Charismatic Conqueror N300',
        description='Unveränderte Hauptliste mit korrigierter Charismatic-Conqueror- und Gegnerlogik.',
        completed=sum(outcomes[x] for x in ('win','loss','draw')),wins=outcomes['win'],
        outcomes=dict(outcomes),technical_limits=outcomes['limit']+outcomes['technical_limit'],
        errors=outcomes['error'])
    (run/'summary.json').write_text(json.dumps(summary,indent=2,ensure_ascii=False)+'\n')
    (run/'conqueror.json').write_text(json.dumps(dict(conqueror),indent=2)+'\n')
    extra='<p><a href="conqueror.json">Conqueror-Ereignisse</a> · <a href="analysis.md">Analyse</a></p>'
    (run/'report.html').write_text(render_run(run,'B4').replace('</body>',extra+'</body>'))
    print(summary)
    print('Conqueror',dict(conqueror))
    print(next(r for r in cards if r['card']=='Charismatic Conqueror'))


if __name__ == '__main__':
    main()
