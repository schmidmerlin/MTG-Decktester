"""Render the recorded Zurgo land/mana matrix without running games."""
import csv
import html
import gzip
import json
import math
import sys
from collections import Counter, defaultdict
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(ROOT),str(ROOT/'tools')]
from render_report_shell import render_run
from report_zurgo_n700 import interval,table,dump
from projects.zurgo.review_adapter import submitted
from projects.zurgo.sideboard_preflight import load_pool

def main():
    run=ROOT/'projects/zurgo/results/2026-12-30-b4-mana-matrix'
    assert (run/'complete.json').exists()
    cfg=json.loads((run/'run.json').read_text())
    log=run/'results.jsonl'
    stream=log.open() if log.exists() else gzip.open(run/'results.jsonl.gz','rt')
    with stream:rs=[json.loads(s) for s in stream]
    assert len(rs)==len({r['id'] for r in rs})==734
    assert all(r['n']==300 for r in rs)
    ref=json.loads((run/'reference.json').read_text())
    valid={'win','loss','draw'}
    refinds=[i for i,r in enumerate(ref) if r['outcome'] in valid][:300]
    assert len(refinds)==300
    data,z=submitted();_,_,_,extra=load_pool();data.update(extra)
    pool=ROOT/'projects/zurgo/experiments/mana-matrix'
    data.update(json.loads((pool/'oracle.json').read_text()))
    variants={v['id']:v for v in cfg['variants']}
    assert set(variants)=={r['id'] for r in rs}
    baseline=json.loads((ROOT/'projects/zurgo/experiments/b4-36-retest-pool/list.json').read_text())['maindeck']
    names=list(dict.fromkeys(baseline+[r['incoming'] for r in rs]+['Zurgo Stormrender']))
    stats={n:{m:Counter() for m in ('overall','drawn','played','t4','tutored')} for n in names}
    for n in set(baseline)|{'Zurgo Stormrender'}:
        for i in refinds:
            r=ref[i];win=r['outcome']=='win'
            stats[n]['overall']['n']+=1;stats[n]['overall']['wins']+=win
            for m in ('drawn','played','t4','tutored'):
                if n=='Zurgo Stormrender' and m in ('drawn','t4'):continue
                if n in r.get(m,[]):
                    stats[n][m]['n']+=1;stats[n][m]['wins']+=win
    swaps=[];outcomes=Counter()
    for r in rs:
        inc=r['incoming'];cut=r['outgoing'];outcomes.update(r['outcomes'])
        assert len(r['paired_indices'])==300
        stats[inc]['overall']['n']+=300;stats[inc]['overall']['wins']+=r['wins']
        for m,c in r['metrics'].items():
            stats[inc][m]['n']+=c.get(inc+'|n',0)
            stats[inc][m]['wins']+=c.get(inc+'|wins',0)
        dr=r['metrics']['drawn'];pl=r['metrics']['played'];t4=r['metrics']['t4']
        def wr(c):
            n=c.get(inc+'|n',0);return 100*c.get(inc+'|wins',0)/n if n else ''
        swaps.append(dict(id=r['id'],group=r['group'],incoming=inc,outgoing=cut,n=300,
            wins=r['wins'],reference_wins=r['reference_wins'],wr=100*r['wins']/300,
            reference_wr=100*r['reference_wins']/300,delta_pp=r['delta_pp'],
            lo_pp=r['lo_pp'],hi_pp=r['hi_pp'],drawn_n=dr.get(inc+'|n',0),drawn_wr=wr(dr),
            played_n=pl.get(inc+'|n',0),played_wr=wr(pl),t4_n=t4.get(inc+'|n',0),t4_wr=wr(t4)))
    swaps.sort(key=lambda r:(-r['delta_pp'],r['incoming'],r['outgoing']))
    table(run/'swaps.csv',swaps)
    rows=[]
    for n in names:
        typ=data[n]['type_line'].split(' // ')[0]
        cat=('Commander' if n=='Zurgo Stormrender' else 'Land' if 'Land' in typ or n in ('Fell the Profane // Fell Mire','Malakir Rebirth // Malakir Mire') else
             'Mana/Ramp' if n in ('Arcane Signet','Sol Ring','Talisman of Conviction','Talisman of Hierarchy','Dark Ritual') or n in {r['incoming'] for r in rs if r['group']=='mana'} else
             'Interaction/Protection' if any(x in typ for x in ('Instant','Sorcery')) else
             'Creature' if 'Creature' in typ else 'Utility')
        row=dict(bracket='B4',card=n,origin='Main' if n in baseline or n=='Zurgo Stormrender' else 'Testboard',category=cat)
        for m,c in stats[n].items():
            nn=c['n'];w=c['wins'];wr,lo,hi=interval(w,nn)
            row.update({m+'_n':nn,m+'_wins':w,m+'_wr':wr,m+'_lo':lo,m+'_hi':hi})
        rows.append(row)
    for m in ('drawn','played','t4'):
        eligible=sorted((r for r in rows if r[m+'_n']>=20),key=lambda r:-r[m+'_wr'])
        last=None
        for i,r in enumerate(eligible,1):
            if r[m+'_wr']!=last:rank=i;last=r[m+'_wr']
            r[m+'_rank']=rank
    for r in rows:
        ranks=[r.get(m+'_rank') for m in ('drawn','played','t4')]
        for m in ('drawn','played','t4'):r.setdefault(m+'_rank','')
        r['rank_sum']=sum(ranks) if all(isinstance(x,int) for x in ranks) else ''
    rows.sort(key=lambda r:(r['rank_sum']=='',r['rank_sum'] or 999,r['card']))
    table(run/'cards.csv',rows)
    dump(run/'summary.json',dict(report_title='Zurgo · B4 · Land- und Mana-Matrix N300',
        description='734 unabhängige Einzel-Swaps. Mainboard-Karten aus 300 gültigen Referenzspielen, neue Karten über ihre gepaarten Varianten gepoolt.',
        land_metric_schema=cfg.get('land_metric_schema','natural-only-legacy'),
        technical_limits=outcomes['technical_limit']+outcomes['limit'],
        outcomes={'B4 '+k:v for k,v in outcomes.items()}))
    dump(run/'selection.json',dict(reference='B4 36 lands with Blade Historian and Talisman of Conviction',n=300,variants=734))
    (run/'sources.csv').write_text('bracket,card,origin,source,n,wr\n')
    (run/'composition.csv').write_text('bracket,metric,count,n,wr\n')
    best=swaps[0]
    ranked=defaultdict(list)
    for r in swaps:ranked[r['incoming']].append(r)
    ranking=[]
    for n,rr in ranked.items():
        dn=sum(r['drawn_n'] for r in rr)
        # Exact wins are taken from the recorded integer counters.
        dw=sum(next(x for x in rs if x['id']==r['id'])['metrics']['drawn'].get(n+'|wins',0) for r in rr)
        ranking.append((n,100*dw/dn if dn else 0,dn,sum(r['delta_pp'] for r in rr)/len(rr)))
    ranking.sort(key=lambda x:-x[1])
    text='# Zurgo B4 · Land- und Mana-Matrix\n\n'
    text+='734 Einzel-Swaps, jeweils 300 gültige Paare. 704 Land- und 30 Mana-Vergleiche. '
    text+='Die Referenz ist die unveränderte B4-Liste mit 36 Landslots.\n\n'
    text+=f"Beste beobachtete Deck-Differenz {best['delta_pp']:+.2f} PP, {best['incoming']} für {best['outgoing']}. "
    text+='Gleichstände und vollständige Ergebnisse stehen in swaps.csv.\n\n'
    text+='Die Kartenwerte des Mainboards stammen aus 300 gültigen Referenzspielen. Neue Karten sind über alle 300-Paare ihrer Varianten gepoolt. '
    text+='Gemeinsame Seeds und wiederholte Karten machen diese Beobachtungen abhängig. Die Konfidenzintervalle der Karten sind deskriptive Wilson-Intervalle. '
    text+='Deck-Δ verwendet gepaarte approximative 95%-Intervalle. Bei 734 Vergleichen sind Spitzenwerte explorativ.\n\n'
    text+='Simian Spirit Guide wurde nach einem fehlenden 2/2-Kartenwert korrigiert und in allen fünf Varianten neu getestet. '
    text+='Die 702 zuvor abgeschlossenen Varianten enthielten ihn nicht. Details stehen in resume_audit.json.\n\n'
    text+='Empfehlung: Die besten Land-Swaps mit neuen Seeds bestätigen, danach Mana-Swaps getrennt prüfen. Keine automatische Übernahme.\n'
    (run/'analysis.md').write_text(text)
    page=render_run(run,'B4')
    cols=[('incoming','Rein'),('outgoing','Raus'),('group','Gruppe'),('wr','WR %'),('reference_wr','Ref %'),
          ('delta_pp','Δ PP'),('lo_pp','95% unten'),('hi_pp','95% oben'),('drawn_wr','Drawn WR'),('drawn_n','Drawn N'),('played_wr','Played WR'),('played_n','Played N'),('t4_wr','T4 WR'),('t4_n','T4 N')]
    h='<h2>Alle 734 Einzel-Swaps</h2><p><a href="swaps.csv">Swap CSV</a></p><table><thead><tr>'
    h+=''.join(f'<th tabindex="0" onclick="sortSwap(this,{i})">{label}</th>' for i,(_,label) in enumerate(cols))
    h+='</tr></thead><tbody>'
    for r in swaps:
        h+='<tr>'+''.join('<td>'+html.escape(f'{r[k]:.2f}' if isinstance(r[k],float) else str(r[k]))+'</td>' for k,_ in cols)+'</tr>'
    h+='</tbody></table><script>function sortSwap(th,i){let t=th.closest("table"),b=t.tBodies[0],a=[...b.rows],d=th.dataset.dir==="1"?-1:1;th.dataset.dir=d;a.sort((x,y)=>{let u=x.cells[i].textContent,v=y.cells[i].textContent;return d*(u!==""&&v!==""&&!isNaN(+u)&&!isNaN(+v)?+u-+v:u.localeCompare(v))});a.forEach(x=>b.appendChild(x))}</script>'
    if cfg.get('land_metric_schema') == 'fetch-inclusive-v1':
        h+='<p>Landmetriken enthalten erfolgreiche Fetch-Ziele in Drawn, Played und T4 bis Ende des eigenen vierten Zuges. Ein Land zählt je Spiel und Kennzahl höchstens einmal.</p>'
    else:
        h+='<p>Historische Auswertung ohne fetch-inklusive Landmetriken.</p>'
    h+='<h2>Methodik und Grenzen</h2><p>'+html.escape(text).replace('\n','<br>')+'</p>'
    (run/'report.html').write_text(page.replace('</body>',h+'</body>'))
    print('Complete:',len(swaps),'outcomes:',dict(outcomes))
    for n,wr,nn,d in ranking:print(n,round(wr,2),nn,round(d,3))
if __name__=='__main__':main()
