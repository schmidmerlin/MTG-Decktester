"""Summarise recorded targeted GC swaps; never runs games."""
import argparse
from collections import Counter
import gzip
import json
import math
from pathlib import Path
import sys

ROOT=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(ROOT),str(ROOT/'tools')]
from projects.zurgo.run_gc_targeted import build, IN, OUT, N
from projects.zurgo.review_adapter import submitted
from projects.zurgo.sideboard_preflight import load_pool
from projects.zurgo.run_b3_presence import is_land
from report_zurgo_land_shortlist import table, paired
from report_zurgo_n700 import interval
from render_report_shell import render_run

VALID={'win','loss','draw'}


def main():
    p=argparse.ArgumentParser()
    p.add_argument('--run',type=Path,required=True)
    run=p.parse_args().run
    assert (run/'complete.json').exists()
    arms=build()
    raw={}
    outcomes=Counter()
    for a in arms:
        with gzip.open(run/'games'/(a['id']+'.jsonl.gz'),'rt') as f:
            rows=[json.loads(l) for l in f]
        assert len(rows)==N and [g['index'] for g in rows]==list(range(N))
        assert [g['seed'] for g in rows]==[g['seed'] for g in raw.get('reference',rows)]
        raw[a['id']]=rows
        outcomes.update(g['outcome'] for g in rows)
    ref=raw['reference']
    swaps=[dict(incoming=a['incoming'],outgoing=a['outgoing'],**paired(raw[a['id']],ref))
           for a in arms[1:]]
    swaps.sort(key=lambda r:-float(r['delta_pp']))
    table(run/'swaps.csv',swaps)
    candidates=[]
    for name in IN:
        selected=[a for a in arms[1:] if a['incoming']==name]
        ds=[]
        for i in range(N):
            if ref[i]['outcome'] not in VALID: continue
            valid=[raw[a['id']][i] for a in selected if raw[a['id']][i]['outcome'] in VALID]
            if valid:
                ds.append(sum(g['outcome']=='win' for g in valid)/len(valid)-int(ref[i]['outcome']=='win'))
        mean=sum(ds)/len(ds) if ds else 0
        se=math.sqrt(sum((d-mean)**2 for d in ds)/(len(ds)-1)/len(ds)) if len(ds)>1 else 0
        candidates.append(dict(card=name,seed_n=len(ds),mean_delta_pp=100*mean,
                               lo_pp=100*(mean-1.96*se),hi_pp=100*(mean+1.96*se)))
    candidates.sort(key=lambda r:-r['mean_delta_pp'])
    table(run/'candidates.csv',candidates)
    data,_=submitted()
    data.update(load_pool()[3])
    data.update(json.loads((ROOT/'projects/zurgo/experiments/b4-gc-explore/oracle.json').read_text()))
    names=list(dict.fromkeys(arms[0]['deck']+IN+['Zurgo Stormrender']))
    stats={n:{m:Counter() for m in ('overall','drawn','played','t4','tutored')} for n in names}
    for a in arms:
        deck=set(a['deck'])|{'Zurgo Stormrender'}
        for g in raw[a['id']]:
            if g['outcome'] not in VALID: continue
            win=int(g['outcome']=='win')
            for n in deck:
                stats[n]['overall'].update(n=1,wins=win)
            for m in ('drawn','played','t4','tutored'):
                for n in set(g.get(m,[])) & deck:
                    if n=='Zurgo Stormrender' and m in ('drawn','t4'):continue
                    stats[n][m].update(n=1,wins=win)
    cards=[]
    for n in names:
        typ=data[n]['type_line'].split(' // ')[0]
        cat=('Commander' if n=='Zurgo Stormrender' else 'Land' if is_land(n,data) else
             'Mana/Ramp' if n in ('Sol Ring','Arcane Signet','Dark Ritual','Talisman of Conviction',
                                  'Talisman of Hierarchy',"Jeska's Will") else
             'Interaction/Protection' if any(t in typ for t in ('Instant','Sorcery')) else
             'Creature' if 'Creature' in typ else 'Utility')
        r=dict(bracket='B4',card=n,origin='GC candidate' if n in IN else 'Main',category=cat)
        for m,c in stats[n].items():
            wr,lo,hi=interval(c['wins'],c['n'])
            r.update({m+'_n':c['n'],m+'_wins':c['wins'],m+'_wr':wr,m+'_lo':lo,m+'_hi':hi})
        cards.append(r)
    for m in ('drawn','played','t4'):
        ranked=sorted((r for r in cards if r[m+'_n']>=20),key=lambda r:-r[m+'_wr'])
        last=None
        for i,r in enumerate(ranked,1):
            if r[m+'_wr']!=last:
                rank,last=i,r[m+'_wr']
            r[m+'_rank']=rank
    for r in cards:
        ranks=[r.setdefault(m+'_rank','') for m in ('drawn','played','t4')]
        r['rank_sum']=sum(ranks) if all(isinstance(x,int) for x in ranks) else ''
    cards.sort(key=lambda r:(r['rank_sum']=='',r['rank_sum'] or 9999,r['card']))
    table(run/'cards.csv',cards)
    (run/'sources.csv').write_text('bracket,card,origin,source,n,wr\n')
    (run/'composition.csv').write_text('bracket,metric,count,n,wr\n')
    (run/'selection.json').write_text(json.dumps(dict(incoming=IN,outgoing=OUT,n=N),indent=2)+'\n')
    (run/'summary.json').write_text(json.dumps(dict(report_title='Zurgo B4 · Gezielte GC-Wechsel',
        description='15 einzelne Wechsel mit gepaarter Referenz, alle Kartenmetriken aus gültigen Spielen.',
        completed=sum(outcomes[k] for k in VALID),wins=outcomes['win'],outcomes=dict(outcomes),
        technical_limits=outcomes['limit']+outcomes['technical_limit'],errors=outcomes['error']),
        indent=2,ensure_ascii=False)+'\n')
    import html
    def tab(title,rs,keys):
        return '<h2>'+title+'</h2><table><thead><tr>'+''.join('<th>'+html.escape(k)+'</th>' for k in keys)+ '</tr></thead><tbody>'+''.join(
            '<tr>'+''.join('<td>'+html.escape(str(r.get(k,'')))+'</td>' for k in keys)+'</tr>' for r in rs)+'</tbody></table>'
    extra='<p><a href="swaps.csv">Alle Einzelwechsel</a> · <a href="candidates.csv">Kandidaten</a> · <a href="analysis.md">Analyse</a></p>'
    extra+=tab('Kandidaten',candidates,['card','seed_n','mean_delta_pp','lo_pp','hi_pp'])
    extra+=tab('Einzelwechsel',swaps,['incoming','outgoing','n','wins','reference_wins','delta_pp','lo_pp','hi_pp'])
    extra+='<p>Delta in Prozentpunkten gegenüber der gepaarten Referenz. Kandidatenmittel über fünf Austausche, Unsicherheit über gemeinsame Seeds. Keine Korrektur für Mehrfachvergleiche.</p>'
    (run/'report.html').write_text(render_run(run,'B4').replace('</body>',extra+'</body>'))
    print(dict(outcomes))
    for r in swaps:print(r['incoming'], 'für',r['outgoing'],round(r['delta_pp'],2),r['n'])
    print(candidates)


if __name__=='__main__':main()
