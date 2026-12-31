"""Combine compatible recorded land tests. Does not simulate games."""
import argparse
from collections import Counter
import gzip
import hashlib
import html
import json
from pathlib import Path
import sys

ROOT=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(ROOT),str(ROOT/'tools')]
from projects.zurgo import run_fetch_extension as new
from projects.zurgo import run_land_shortlist as old
from projects.zurgo.review_mana import FETCH
from projects.zurgo.review_adapter import submitted
from projects.zurgo.sideboard_preflight import load_pool
from report_zurgo_land_shortlist import paired, table, interval, dump
from render_report_shell import render_run


def load(folder, arm):
    with gzip.open(folder/'games'/(arm['id']+'.jsonl.gz'),'rt',encoding='utf8') as f:
        rows=[json.loads(s) for s in f]
    assert len(rows)==300 and [r['index'] for r in rows]==list(range(300))
    return rows


def main():
    ap=argparse.ArgumentParser()
    ap.add_argument('--run',type=Path,required=True)
    run=ap.parse_args().run
    assert (run/'complete.json').exists()
    arms,plan=new.build()
    _,oldarms=old.build()
    oldmap={(a['incoming'],a['outgoing']):a for a in oldarms[1:]}
    newref=load(run,arms[0]);oldref=load(new.OLD,oldarms[0])
    assert {r['seed'] for r in newref}.isdisjoint(r['seed'] for r in oldref)
    previous={a['id']:load(new.OLD,a) for a in oldarms}
    current={a['id']:load(run,a) for a in arms}
    for rows,ref in [(x,oldref) for x in previous.values()]+[(x,newref) for x in current.values()]:
        assert [r['seed'] for r in rows]==[r['seed'] for r in ref]
    swaps=[]
    for a in arms[1:]:
        prior=oldmap.get((a['incoming'],a['outgoing']))
        nr=current[a['id']]; pr=previous[prior['id']] if prior else []
        ref=oldref if prior else []
        result=paired(pr+nr,ref+newref)
        swaps.append(dict(incoming=a['incoming'],outgoing=a['outgoing'],
            prior_valid=paired(pr,ref)['n'] if prior else 0,
            new_valid=paired(nr,newref)['n'],**result))
    swaps.sort(key=lambda x:(-x['delta_pp'],x['incoming'],x['outgoing']))
    table(run/'swaps.csv',swaps)
    cand=[]
    for side,names,key in [('IN',new.IN,'incoming'),('OUT',new.OUT,'outgoing')]:
        for n in names:
            rr=[r for r in swaps if r[key]==n];total=sum(r['n'] for r in rr)
            cand.append(dict(side=side,card=n,comparisons=len(rr),paired_n=total,
                mean_delta_pp=100*sum(r['wins']-r['reference_wins'] for r in rr)/total))
    cand.sort(key=lambda r:(r['side'],-r['mean_delta_pp']))
    table(run/'candidates.csv',cand)

    data,_=submitted();_,board,lands,extra=load_pool();data.update(extra)
    data.update(json.loads((ROOT/'projects/zurgo/experiments/mana-matrix/oracle.json').read_text()))
    base=arms[0]['deck']
    names=list(dict.fromkeys(base+old.IN+new.IN+board+lands+['Zurgo Stormrender']))
    def card_stats(selected):
        stats={n:{m:Counter() for m in ('overall','drawn','played','t4','tutored')} for n in names}
        outcomes=Counter()
        for arm,rows,has_source in selected:
            deck=set(arm['deck'])|{'Zurgo Stormrender'}
            for g in rows:
                outcomes[g['outcome']]+=1
                if g['outcome'] not in old.VALID:continue
                w=int(g['outcome']=='win')
                for name in deck:
                    stats[name]['overall'].update(n=1,wins=w)
                for metric in ('drawn','played','t4','tutored'):
                    for name in set(g.get(metric,[]))&deck:
                        if name=='Zurgo Stormrender' and metric in ('drawn','t4'):continue
                        if metric=='played' and name in FETCH and not has_source:continue
                        stats[name][metric].update(n=1,wins=w)
                # Coverage denominator for Played on fetch sources includes
                # all valid games with that card, including games where not played.
        rows=[]
        for n in names:
            typ=data.get(n,{}).get('type_line','').split(' // ')[0]
            cat=('Commander' if n=='Zurgo Stormrender' else 'Land' if 'Land' in typ or n in old.IN+new.IN+new.OUT else
                 'Mana/Ramp' if n in ('Sol Ring','Arcane Signet','Talisman of Conviction','Talisman of Hierarchy','Dark Ritual','Phyrexian Altar') else
                 'Interaction/Protection' if any(t in typ for t in ('Instant','Sorcery')) else
                 'Creature' if 'Creature' in typ else 'Utility')
            row=dict(bracket='B4',card=n,origin='Main' if n in base or n=='Zurgo Stormrender' else 'Testboard',category=cat)
            for m,c in stats[n].items():
                nn=c['n'];w=c['wins'];wr,lo,hi=interval(w,nn)
                row.update({m+'_n':nn,m+'_wins':w,m+'_wr':wr,m+'_lo':lo,m+'_hi':hi})
            row['reason']=('Played uses new games only for fetch lands. Old fetch sources were not recorded.'
                           if n in FETCH and row['overall_n'] else '')
            rows.append(row)
        for metric in ('drawn','played','t4'):
            ranked=sorted((r for r in rows if r[metric+'_n']>=20),key=lambda r:-r[metric+'_wr'])
            last=None
            for i,r in enumerate(ranked,1):
                if r[metric+'_wr']!=last:rank=i;last=r[metric+'_wr']
                r[metric+'_rank']=rank
        for r in rows:
            ranks=[r.setdefault(m+'_rank','') for m in ('drawn','played','t4')]
            r['rank_sum']=sum(ranks) if all(isinstance(x,int) for x in ranks) else ''
        rows.sort(key=lambda r:(r['rank_sum']=='',r['rank_sum'] or 999,r['card']))
        return rows,outcomes
    all_games=[(a,previous[a['id']],False) for a in oldarms]+[(a,current[a['id']],True) for a in arms]
    focus_old=[(oldarms[0],oldref,False)]+[(oldmap[(a['incoming'],a['outgoing'])],
                previous[oldmap[(a['incoming'],a['outgoing'])]['id']],False)
                for a in arms[1:] if (a['incoming'],a['outgoing']) in oldmap]
    focus_new=[(a,current[a['id']],True) for a in arms]
    rows,outcomes=card_stats(all_games)
    focused,_=card_stats(focus_old+focus_new)
    table(run/'cards.csv',rows);table(run/'cards_focused.csv',focused)
    table(run/'sources.csv',[]) if False else (run/'sources.csv').write_text('bracket,card,origin,source,n,wr\n')
    (run/'composition.csv').write_text('bracket,metric,count,n,wr\n')
    dump(run/'selection.json',dict(reference='b4-36-land-revert',in_cards=new.IN,out_cards=new.OUT,
        prior_arms=6,new_arms=9,prior_reference_once=True,new_reference_once=True))
    dump(run/'summary.json',dict(report_title='Zurgo B4 · Fetch-Erweiterung 3 × 3',
        description='Sechs Wechsel mit zwei Kohorten, drei mit neuer Kohorte. '
        'Kartenwerte aus allen 30 alten und neun neuen Varianten sowie beiden Referenzen. '
        'Played für Fetchländer nutzt nur neue Partien. cards_focused.csv beschränkt sich auf die neun Wechsel.',
        completed=sum(outcomes[k] for k in old.VALID),wins=outcomes['win'],
        technical_limits=outcomes['limit']+outcomes['technical_limit'],
        outcomes={'B4 '+k:v for k,v in outcomes.items()}))
    page=render_run(run,'B4')
    def htmltable(title,rs):
        keys=list(rs[0]);e=html.escape
        s='<h2>'+e(title)+'</h2><table><thead><tr>'+''.join('<th tabindex="0">'+e(k)+'</th>' for k in keys)+'</tr></thead><tbody>'
        for r in rs:
            s+='<tr>'+''.join('<td>'+e(f'{r[k]:.2f}' if isinstance(r[k],float) else str(r[k]))+'</td>' for k in keys)+'</tr>'
        return s+'</tbody></table>'
    extra='<p>Played der Fetchländer nutzt nur neue Partien. Die alte Kohorte speicherte die Fetch-Quelle nicht. ' \
        'Drawn und T4 enthalten erfolgreiche Fetch-Ziele. Die gepaarten Intervalle sind explorativ.</p>'
    extra+='<p><a href="swaps.csv">Alle Wechsel</a> · <a href="candidates.csv">Kandidaten</a> · <a href="cards_focused.csv">Fokussierte Kartenwerte</a> · <a href="plan.json">Plan</a></p>'
    extra+=htmltable('Kandidaten',cand)+htmltable('Wechsel nach Delta',swaps)
    extra+='''<script>document.querySelectorAll('h2').forEach(h=>{if(!['Kandidaten','Wechsel nach Delta'].includes(h.textContent))return;let t=h.nextElementSibling;t.querySelectorAll('th').forEach(th=>th.onclick=()=>{let b=t.tBodies[0],i=th.cellIndex,d=th.dataset.dir==='1'?-1:1;th.dataset.dir=d;[...b.rows].sort((a,c)=>{let x=a.cells[i].textContent,y=c.cells[i].textContent;return d*(x!==''&&y!==''&&!isNaN(+x)&&!isNaN(+y)?+x-+y:x.localeCompare(y))}).forEach(r=>b.append(r))})})</script>'''
    (run/'report.html').write_text(page.replace('</body>',extra+'</body>'))
    print('Outcomes',dict(outcomes),'swaps',swaps,'candidates',cand)


if __name__=='__main__':
    main()
