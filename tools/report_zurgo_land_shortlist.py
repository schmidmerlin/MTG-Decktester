"""Aggregate recorded shortlist games. This script never runs simulations."""
import argparse
from collections import Counter
import gzip
import html
import json
import math
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT/'tools')]
from projects.zurgo.run_land_shortlist import build, VALID, IN, OUT, N
from projects.zurgo.review_mana import FETCH
from projects.zurgo.review_adapter import submitted
from projects.zurgo.sideboard_preflight import load_pool
from report_zurgo_n700 import interval, dump
import csv

def table(path, rows):
    with path.open("w", newline="", encoding="utf8") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]), lineterminator="\n")
        w.writeheader()
        w.writerows(rows)

from render_report_shell import render_run


def paired(a, b):
    diffs = [int(x['outcome']=='win')-int(y['outcome']=='win')
             for x,y in zip(a,b) if x['outcome'] in VALID and y['outcome'] in VALID]
    n = len(diffs)
    if n < 2:
        return dict(n=n, wins=0, reference_wins=0, delta_pp='', lo_pp='', hi_pp='')
    wins = sum(x['outcome']=='win' for x,y in zip(a,b) if x['outcome'] in VALID and y['outcome'] in VALID)
    rw = wins-sum(diffs)
    d = sum(diffs)/n
    se = math.sqrt(sum((x-d)**2 for x in diffs)/(n-1)/n)
    return dict(n=n,wins=wins,reference_wins=rw,delta_pp=100*d,
                lo_pp=100*(d-1.96*se),hi_pp=100*(d+1.96*se))


def main():
    p=argparse.ArgumentParser()
    p.add_argument('--run',type=Path,required=True)
    run=p.parse_args().run
    assert (run/'complete.json').exists()
    cfg,arms=build()
    raw={}; outcomes=Counter()
    for arm in arms:
        with gzip.open(run/'games'/(arm['id']+'.jsonl.gz'),'rt',encoding='utf8') as f:
            rows=[json.loads(l) for l in f]
        assert len(rows)==N and [r['index'] for r in rows]==list(range(N))
        assert [r['seed'] for r in rows]==[r['seed'] for r in raw.get('reference',rows)]
        raw[arm['id']]=rows
        outcomes.update(r['outcome'] for r in rows)
    ref=raw['reference']; swaps=[]
    for arm in arms[1:]:
        stats=paired(raw[arm['id']],ref)
        swaps.append(dict(id=arm['id'],incoming=arm['incoming'],outgoing=arm['outgoing'],**stats))
    swaps.sort(key=lambda x:(-x['delta_pp'],x['incoming'],x['outgoing']))
    table(run/'swaps.csv',swaps)
    candidates=[]
    for side,names,key in [('IN',IN,'incoming'),('OUT',OUT,'outgoing')]:
        for name in names:
            ss=[s for s in swaps if s[key]==name]
            n=sum(s['n'] for s in ss)
            candidates.append(dict(side=side,card=name,comparisons=len(ss),paired_n=n,
                mean_delta_pp=sum(s['wins']-s['reference_wins'] for s in ss)*100/n if n else '',
                min_delta_pp=min(s['delta_pp'] for s in ss if s['n']>=2),
                max_delta_pp=max(s['delta_pp'] for s in ss if s['n']>=2)))
    candidates.sort(key=lambda r:(r['side'], -r['mean_delta_pp']))
    table(run/'candidates.csv',candidates)
    data,_=submitted();_,board,lands,extra=load_pool();data.update(extra)
    data.update(json.loads((ROOT/'projects/zurgo/experiments/mana-matrix/oracle.json').read_text()))
    names=list(dict.fromkeys(cfg['maindeck']+IN+board+lands+['Zurgo Stormrender']))
    stats={n:{m:Counter() for m in ('overall','drawn','played','t4','tutored','fetched','fetched_t4')}
           for n in names}
    for arm in arms:
        deck=set(arm['deck'])|{'Zurgo Stormrender'}
        for game in raw[arm['id']]:
            if game['outcome'] not in VALID:continue
            win=game['outcome']=='win'
            for name in deck:
                stats[name]['overall'].update(n=1,wins=int(win))
            for metric in ('drawn','played','t4','tutored','fetched','fetched_t4'):
                for name in set(game.get(metric,[])) & deck:
                    if name=='Zurgo Stormrender' and metric in ('drawn','t4'):continue
                    stats[name][metric].update(n=1,wins=int(win))
    source_tracking=all('fetch_sources' in g for rr in raw.values() for g in rr if g['outcome'] in VALID)
    cards=[]
    for name in names:
        typ=data.get(name,{}).get('type_line','').split(' // ')[0]
        cat=('Commander' if name=='Zurgo Stormrender' else 'Land' if 'Land' in typ or name in IN+OUT else
             'Mana/Ramp' if name in ('Sol Ring','Arcane Signet','Talisman of Conviction',
                'Talisman of Hierarchy','Dark Ritual','Phyrexian Altar') else
             'Interaction/Protection' if any(t in typ for t in ('Instant','Sorcery')) else
             'Creature' if 'Creature' in typ else 'Utility')
        row=dict(bracket='B4',card=name,origin='Main' if name in cfg['maindeck'] or name=='Zurgo Stormrender' else 'Testboard',category=cat)
        for metric,c in stats[name].items():
            n=c['n'];w=c['wins'];wr,lo,hi=interval(w,n)
            row.update({metric+'_n':n,metric+'_wins':w,metric+'_wr':wr,metric+'_lo':lo,metric+'_hi':hi})
        row['reason']=''
        if name in FETCH and not source_tracking:
            # The run recorded fetched targets, but not the played fetch source.
            for field in ('n','wins'): row['played_'+field]=0
            for field in ('wr','lo','hi'): row['played_'+field]=''
            row['reason']='Played fehlt. Die Fetch-Quelle wurde im Lauf nicht gespeichert.'
        cards.append(row)
    for metric in ('drawn','played','t4'):
        eligible=sorted((r for r in cards if isinstance(r[metric+'_n'],int) and r[metric+'_n']>=20),key=lambda r:-r[metric+'_wr'])
        last=None
        for i,r in enumerate(eligible,1):
            if r[metric+'_wr']!=last:rank=i;last=r[metric+'_wr']
            r[metric+'_rank']=rank
    for r in cards:
        ranks=[r.setdefault(m+'_rank','') for m in ('drawn','played','t4')]
        r['rank_sum']=sum(ranks) if all(isinstance(x,int) for x in ranks) else ''
    cards.sort(key=lambda r:(r['rank_sum']=='',r['rank_sum'] if r['rank_sum']!='' else 9999,r['card']))
    table(run/'cards.csv',cards)
    (run/'sources.csv').write_text('bracket,card,origin,source,n,wr\n')
    # No composition claims are made by this experiment.
    (run/'composition.csv').write_text('bracket,metric,count,n,wr\n')
    completed=sum(outcomes[k] for k in VALID)
    dump(run/'selection.json',dict(reference='b4-36-land-revert',in_cards=IN,out_cards=OUT,n=N,arms=31))
    dump(run/'summary.json',dict(report_title='Zurgo B4 · Land-Shortlist 5 × 6',
        description='30 Einzelwechsel mit je 300 Versuchen und einer gemeinsamen Referenz. '
        'Drawn, Played und T4 enthalten erfolgreiche Fetch-Ziele. Kartenwerte aus allen gültigen Spielen, Referenz einmal gezählt. '
        'Played für Fetchländer selbst fehlt in diesem Lauf. Die Quelle wurde nicht protokolliert und ist nicht rekonstruierbar.',
        completed=completed,wins=outcomes['win'],technical_limits=outcomes['technical_limit']+outcomes['limit'],
        outcomes={'B4 '+k:v for k,v in outcomes.items()}))
    page=render_run(run,'B4')
    def tab(title,rows):
        keys=list(rows[0]);e=html.escape
        out='<h2>'+e(title)+'</h2><table><thead><tr>'
        out+=''.join('<th tabindex="0">'+e(k)+'</th>' for k in keys)+'</tr></thead><tbody>'
        for r in rows:
            out+='<tr>'+''.join('<td>'+e(f'{r[k]:.2f}' if isinstance(r[k],float) else str(r[k]))+'</td>' for k in keys)+'</tr>'
        return out+'</tbody></table>'
    extra='<p>Played für Fetchländer selbst fehlt in diesem Lauf. Die Quelle wurde nicht gespeichert. Diese Werte und Rangplätze bleiben leer. Fetch-Ziele sind enthalten.</p><p>Δ ist die gepaarte Deck-WR-Differenz in Prozentpunkten. Bei OUT bedeutet positiv, dass das Entfernen im Mittel half. Die gleichen Seeds werden mehrfach verwendet. Intervalle sind explorativ und nicht für Mehrfachvergleiche korrigiert.</p>'
    extra+='<p><a href="swaps.csv">Alle Wechsel</a> · <a href="candidates.csv">Kandidaten</a> · <a href="cards.csv">Alle Karten</a> · <a href="plan.json">Testplan</a></p>'
    extra+=tab('Kandidaten',candidates)+tab('Swap-Reihenfolge nach beobachtetem Δ',swaps)
    extra+='<p>Die Reihenfolge ist eine Hypothese. Wechsel können sich gegenseitig beeinflussen. Es wurden keine kombinierten Deckänderungen getestet.</p>'
    page=page.replace('</body>',extra+'<script>document.querySelectorAll("th").forEach(th=>{if(th.closest("table").dataset.shortlist)return;});document.querySelectorAll("h2").forEach(h=>{if(!["Kandidaten","Swap-Reihenfolge nach beobachtetem Δ"].includes(h.textContent))return;let t=h.nextElementSibling;if(!t||t.tagName!=="TABLE")return;t.querySelectorAll("th").forEach(th=>th.onclick=()=>{let b=t.tBodies[0],i=th.cellIndex,d=th.dataset.dir==="1"?-1:1;th.dataset.dir=d;[...b.rows].sort((a,c)=>{let x=a.cells[i].textContent,y=c.cells[i].textContent;return d*(x!==""&&y!==""&&!isNaN(+x)&&!isNaN(+y)?+x-+y:x.localeCompare(y))}).forEach(r=>b.append(r))})})</script></body>')
    (run/'report.html').write_text(page)
    print('Attempts',sum(outcomes.values()),'outcomes',dict(outcomes))
    print('Top swaps',swaps[:5])
    print('Candidates',candidates)


if __name__=='__main__':main()
