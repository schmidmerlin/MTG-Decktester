"""Report recorded GC exploration; does not simulate games."""
import argparse
from collections import Counter
import gzip
import json
import math
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from projects.zurgo.run_gc_explore import build, GAMES, VALID
from projects.zurgo.review_adapter import submitted
from projects.zurgo.sideboard_preflight import load_pool
from projects.zurgo.run_b3_presence import is_land
from tools.report_zurgo_land_shortlist import table, interval
from tools.render_report_shell import render_run


def main():
    p = argparse.ArgumentParser()
    p.add_argument('--run', type=Path, required=True)
    run = p.parse_args().run
    assert (run/'complete.json').exists()
    base, candidates, _, arms = build()
    refs = [dict(id=f'b{b}-reference', block=b, incoming=[], outgoing=[], deck=base) for b in range(6)]
    data, _ = submitted()
    data.update(load_pool()[3])
    data.update(json.loads((ROOT/'projects/zurgo/experiments/b4-gc-explore/oracle.json').read_text()))
    names = list(dict.fromkeys(base + candidates + ['Zurgo Stormrender']))
    stats = {n: {m: Counter() for m in ('overall','drawn','played','t4','tutored')} for n in names}
    presence = {n: {True: Counter(), False: Counter()} for n in names}
    outcomes, actions, choices = Counter(), Counter(), Counter()
    rows, block_values, game_values = [], {}, {}
    for arm in refs + arms:
        with gzip.open(run/'games'/(arm['id']+'.jsonl.gz'), 'rt') as f:
            games = [json.loads(l) for l in f]
        assert len(games) == GAMES
        deck = set(arm['deck']) | {'Zurgo Stormrender'}
        game_values[arm['id']] = games
        wins = valid = 0
        for g in games:
            outcomes[g['outcome']] += 1
            if g['outcome'] not in VALID:
                continue
            valid += 1
            win = int(g['outcome'] == 'win')
            wins += win
            actions.update(g.get('actions', {}))
            choices.update(g.get('tutor_choices', {}))
            for n in deck:
                stats[n]['overall'].update(n=1,wins=win)
            for m in ('drawn','played','t4','tutored'):
                for n in set(g.get(m, [])) & deck:
                    if n == 'Zurgo Stormrender' and m in ('drawn','t4'):
                        continue
                    stats[n][m].update(n=1,wins=win)
        if arm['incoming']:
            for n in names:
                presence[n][n in deck].update(n=valid,wins=wins)
        block_values[arm['id']] = (wins,valid)
    for a in arms:
        w,n = block_values[a['id']]
        rw,rn = block_values[f"b{a['block']}-reference"]
        diffs = [int(x['outcome']=='win')-int(y['outcome']=='win')
                 for x,y in zip(game_values[a['id']], game_values[f"b{a['block']}-reference"])
                 if x['outcome'] in VALID and y['outcome'] in VALID]
        d = sum(diffs)/len(diffs) if diffs else 0
        se = math.sqrt(sum((x-d)**2 for x in diffs)/(len(diffs)-1)/len(diffs)) if len(diffs)>1 else 0
        rows.append(dict(variant=a['id'], incoming=' | '.join(a['incoming']),
                         outgoing=' | '.join(a['outgoing']), wins=w,n=n,
                         reference_wins=rw,reference_n=rn,paired_n=len(diffs),
                         paired_delta_pp=100*d,paired_lo_pp=100*(d-1.96*se),paired_hi_pp=100*(d+1.96*se),
                         delta_pp=100*(w/n-rw/rn) if n and rn else ''))
    table(run/'variants.csv', sorted(rows,key=lambda r: -float(r['delta_pp'] or 0)))
    cards = []
    for n in names:
        typ = data.get(n,{}).get('type_line','').split(' // ')[0]
        cat = ('Commander' if n == 'Zurgo Stormrender' else 'Land' if is_land(n,data) else
               'Mana/Ramp' if n in ('Sol Ring','Arcane Signet','Dark Ritual','Jeska\'s Will',
                                    'Smothering Tithe','Talisman of Conviction','Talisman of Hierarchy') else
               'Interaction/Protection' if any(t in typ for t in ('Instant','Sorcery')) else
               'Creature' if 'Creature' in typ else 'Utility')
        r = dict(bracket='B4',card=n,origin='GC candidate' if n in candidates else 'Main',category=cat)
        for m,c in stats[n].items():
            wr,lo,hi=interval(c['wins'],c['n'])
            r.update({m+'_n':c['n'],m+'_wins':c['wins'],m+'_wr':wr,m+'_lo':lo,m+'_hi':hi})
        a,b=presence[n][True],presence[n][False]
        r.update(presence_n=a['n'], absence_n=b['n'],
                 delta_pp=100*(a['wins']/a['n']-b['wins']/b['n']) if a['n'] and b['n'] else '')
        cards.append(r)
    for m in ('drawn','played','t4'):
        ranked=sorted((r for r in cards if r[m+'_n']>=20),key=lambda r:-r[m+'_wr'])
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
    gc=sorted((r for r in cards if r['card'] in candidates),
              key=lambda r: -(r['delta_pp'] if r['delta_pp'] != '' else -999))
    for r in gc:
        name = r['card']
        ds = []
        for block in range(6):
            groups = {True: Counter(), False: Counter()}
            for arm in arms:
                if arm['block'] == block:
                    w,n = block_values[arm['id']]
                    groups[name in arm['deck']].update(w=w,n=n)
            a,b = groups[True],groups[False]
            if a['n'] and b['n']:
                ds.append(a['w']/a['n']-b['w']/b['n'])
        mean=sum(ds)/len(ds) if ds else 0
        se=math.sqrt(sum((d-mean)**2 for d in ds)/(len(ds)-1)/len(ds)) if len(ds)>1 else 0
        r.update(blocks=len(ds), delta_block_pp=100*mean,
                 delta_lo_pp=100*(mean-2.571*se),delta_hi_pp=100*(mean+2.571*se))
    table(run/'candidates.csv',gc)
    (run/'sources.csv').write_text('bracket,card,origin,source,n,wr\n')
    (run/'composition.csv').write_text('bracket,metric,count,n,wr\n')
    completed=sum(outcomes[k] for k in VALID)
    (run/'selection.json').write_text(json.dumps(dict(candidates=candidates,variants=len(arms),
        games_per_arm=GAMES,reference_blocks=6,swaps_per_variant=4),indent=2,ensure_ascii=False)+'\n')
    (run/'summary.json').write_text(json.dumps(dict(report_title='Zurgo B4 · Game Changer Exploration',
        metric_schema=json.loads((run/'plan.json').read_text()).get('metric_schema','legacy') if (run/'plan.json').exists() else 'legacy',
        description='48 zufällige Vierfach-Swaps, sechs Referenzblöcke. Delta aus Varianten mit minus ohne Karte. '
        'Mehrfachwechsel und gemeinsame Seeds erzeugen Abhängigkeiten. Alle Kartenwerte aus gültigen Spielen.',
        completed=completed,wins=outcomes['win'],outcomes=dict(outcomes),technical_limits=outcomes['limit']+outcomes['technical_limit'],
        errors=outcomes['error']),indent=2,ensure_ascii=False)+'\n')
    (run/'behavior.json').write_text(json.dumps(dict(outcomes=outcomes,actions=actions,
        tutor_evaluation_calls=choices,warning='Tutor counts include previews and are not resolved searches.'),
        indent=2,ensure_ascii=False)+'\n')
    def tab(title, records, keys):
        import html
        return '<h2>'+title+'</h2><table><thead><tr>'+''.join('<th>'+html.escape(k)+'</th>' for k in keys)+ '</tr></thead><tbody>'+''.join(
            '<tr>'+''.join('<td>'+html.escape(str(r.get(k,'')))+'</td>' for k in keys)+'</tr>' for r in records)+'</tbody></table>'
    page=render_run(run,'B4')
    extra='<p><a href="candidates.csv">GC-Kandidaten</a> · <a href="variants.csv">Varianten</a> · <a href="cards.csv">Alle Karten</a> · <a href="behavior.json">Pilotereignisse</a></p>'
    extra+='<p>Delta ist die beobachtete Deck-WR mit minus ohne Karte in den 48 Varianten. Es ist kein isolierter Karteneffekt. T4 und Karten-WRs sind bedingte Werte. Fetch-Ziele sind enthalten.</p>'
    extra+=tab('Game Changer',gc,['card','delta_pp','presence_n','absence_n','drawn_n','drawn_wr','played_n','played_wr','t4_n','t4_wr','delta_lo_pp','delta_hi_pp'])
    (run/'report.html').write_text(page.replace('</body>',extra+'</body>'))
    print('Outcomes',dict(outcomes))
    for r in gc:
        print(r['card'], 'delta',round(r['delta_pp'],2),'drawn',r['drawn_n'],r['drawn_wr'],
              'played',r['played_n'],r['played_wr'],'T4',r['t4_n'],r['t4_wr'])


if __name__ == '__main__':
    main()
