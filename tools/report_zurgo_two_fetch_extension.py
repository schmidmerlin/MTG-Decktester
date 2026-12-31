"""Report the two requested extensions with their compatible prior games."""
import argparse
from collections import Counter
import html
from pathlib import Path
import sys

ROOT=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(ROOT),str(ROOT/'tools')]
from projects.zurgo import run_two_fetch_extension as run
from projects.zurgo import run_fetch_extension as mid
from projects.zurgo import run_land_shortlist as old
from projects.zurgo.review_adapter import submitted
from projects.zurgo.sideboard_preflight import load_pool
from projects.zurgo.review_mana import FETCH
from report_zurgo_fetch_extension import load
from report_zurgo_land_shortlist import paired, table, interval, dump
from render_report_shell import render_run


def main():
    p=argparse.ArgumentParser();p.add_argument('--run',type=Path,required=True)
    folder=p.parse_args().run
    assert (folder/'complete.json').exists()
    arms=run.build();midarms,_=mid.build();_,oldarms=old.build()
    midmap={(a['incoming'],a['outgoing']):a for a in midarms[1:]}
    oldmap={(a['incoming'],a['outgoing']):a for a in oldarms[1:]}
    oldref=load(mid.OLD,oldarms[0]);midref=load(run.PRIOR,midarms[0]);ref=load(folder,arms[0])
    refs=[oldref,midref,ref]
    assert len({r['seed'] for rr in refs for r in rr})==900
    selections=[(oldarms[0],oldref,False),(midarms[0],midref,True),(arms[0],ref,True)]
    swaps=[]
    for arm in arms[1:]:
        key=(arm['incoming'],arm['outgoing'])
        previous=[];references=[];counts=[]
        if key in oldmap:
            a=oldmap[key];rr=load(mid.OLD,a)
            assert [g['seed'] for g in rr]==[g['seed'] for g in oldref]
            previous+=rr;references+=oldref;counts.append(paired(rr,oldref)['n'])
            selections.append((a,rr,False))
        else:counts.append(0)
        a=midmap[key];rr=load(run.PRIOR,a)
        assert [g['seed'] for g in rr]==[g['seed'] for g in midref]
        previous+=rr;references+=midref;counts.append(paired(rr,midref)['n'])
        selections.append((a,rr,True))
        rr=load(folder,arm)
        assert [g['seed'] for g in rr]==[g['seed'] for g in ref]
        selections.append((arm,rr,True))
        fresh=paired(rr,ref)
        swaps.append(dict(incoming=key[0],outgoing=key[1],old_valid=counts[0],
            prior_extension_valid=counts[1],new_valid=fresh['n'],
            new_delta_pp=fresh['delta_pp'],**paired(previous+rr,references+ref)))
    swaps.sort(key=lambda x:-x['delta_pp'])
    table(folder/'swaps.csv',swaps)
    data,_=submitted();_,board,lands,extra=load_pool();data.update(extra)
    import json
    data.update(json.loads((ROOT/'projects/zurgo/experiments/mana-matrix/oracle.json').read_text()))
    names=list(dict.fromkeys(arms[0]['deck']+[p[0] for p in run.PAIRS]+board+lands+['Zurgo Stormrender']))
    stats={n:{m:Counter() for m in ('overall','drawn','played','t4','tutored')} for n in names}
    outcomes=Counter()
    for arm,rows,source in selections:
        deck=set(arm['deck'])|{'Zurgo Stormrender'}
        for g in rows:
            outcomes[g['outcome']]+=1
            if g['outcome'] not in old.VALID:continue
            w=int(g['outcome']=='win')
            for n in deck:stats[n]['overall'].update(n=1,wins=w)
            for m in ('drawn','played','t4','tutored'):
                for n in set(g.get(m,[]))&deck:
                    if n=='Zurgo Stormrender' and m in ('drawn','t4'):continue
                    if m=='played' and n in FETCH and not source:continue
                    stats[n][m].update(n=1,wins=w)
    cards=[]
    for n in names:
        typ=data.get(n,{}).get('type_line','').split(' // ')[0]
        cat=('Commander' if n=='Zurgo Stormrender' else 'Land' if 'Land' in typ or n in lands or n in [p[0] for p in run.PAIRS] else
             'Mana/Ramp' if n in ('Sol Ring','Arcane Signet','Talisman of Conviction','Talisman of Hierarchy','Dark Ritual','Phyrexian Altar') else
             'Interaction/Protection' if any(t in typ for t in ('Instant','Sorcery')) else 'Creature' if 'Creature' in typ else 'Utility')
        row=dict(bracket='B4',card=n,origin='Main' if n in arms[0]['deck'] or n=='Zurgo Stormrender' else 'Testboard',category=cat)
        for m,c in stats[n].items():
            nn=c['n'];w=c['wins'];wr,lo,hi=interval(w,nn)
            row.update({m+'_n':nn,m+'_wins':w,m+'_wr':wr,m+'_lo':lo,m+'_hi':hi})
        row['reason']='Played for fetch sources uses newer cohorts only.' if n in FETCH else ''
        cards.append(row)
    for m in ('drawn','played','t4'):
        ranked=sorted((r for r in cards if r[m+'_n']>=20),key=lambda r:-r[m+'_wr'])
        last=None
        for i,r in enumerate(ranked,1):
            if r[m+'_wr']!=last:rank=i;last=r[m+'_wr']
            r[m+'_rank']=rank
    for r in cards:
        ranks=[r.setdefault(m+'_rank','') for m in ('drawn','played','t4')]
        r['rank_sum']=sum(ranks) if all(isinstance(x,int) for x in ranks) else ''
    cards.sort(key=lambda r:(r['rank_sum']=='',r['rank_sum'] or 999,r['card']))
    table(folder/'cards.csv',cards)
    (folder/'sources.csv').write_text('bracket,card,origin,source,n,wr\n')
    (folder/'composition.csv').write_text('bracket,metric,count,n,wr\n')
    dump(folder/'selection.json',dict(pairs=run.PAIRS,reference_once_per_cohort=True))
    dump(folder/'summary.json',dict(report_title='Zurgo B4 · Two fetch extensions',
        description='Nur die beiden angeforderten Wechsel. Kartenwerte aus den relevanten Kohorten und einmaligen Referenzen. '
                    'Played für Fetch-Quellen nur aus den neueren Kohorten.',
        completed=sum(outcomes[k] for k in old.VALID),wins=outcomes['win'],
        technical_limits=outcomes['limit']+outcomes['technical_limit'],
        outcomes={'B4 '+k:v for k,v in outcomes.items()}))
    page=render_run(folder,'B4')
    e=html.escape
    h='<h2>Gepaarte Wechsel</h2><p>Die alte Fetch-Quelle fehlt bei Played. Die Intervalle sind explorativ.</p><table><thead><tr>'
    cols=list(swaps[0])
    h+=''.join('<th>'+e(k)+'</th>' for k in cols)+'</tr></thead><tbody>'
    for r in swaps:
        h+='<tr>'+''.join('<td>'+e(f'{r[k]:.2f}' if isinstance(r[k],float) else str(r[k]))+'</td>' for k in cols)+'</tr>'
    h+='</tbody></table><p><a href="swaps.csv">CSV</a> · <a href="plan.json">Testplan</a></p>'
    (folder/'report.html').write_text(page.replace('</body>',h+'</body>'))
    print('Selected attempts',sum(outcomes.values()),'outcomes',dict(outcomes),'swaps',swaps)


if __name__=='__main__':main()
