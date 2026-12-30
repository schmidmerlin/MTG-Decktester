"""Build the paired N700 report from the recorded game log; never simulate."""
import csv
import json
import math
import sys
from collections import Counter
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'tools'))
sys.path.insert(0,str(ROOT))
from render_report_shell import render_run
from projects.zurgo.review_adapter import submitted
from projects.zurgo.sideboard_preflight import load_pool
def interval(w,n):
    if not n:return '', '', ''
    p=w/n; z=1.959963984540054; den=1+z*z/n
    mid=(p+z*z/(2*n))/den
    rad=z*math.sqrt(p*(1-p)/n+z*z/(4*n*n))/den
    return 100*p, max(0,100*(mid-rad)), min(100,100*(mid+rad))
from tools.report_zurgo_b4_grid import paired

def dump(p,x):
    p.write_text(json.dumps(x,ensure_ascii=False,indent=2)+'\n')
def table(p,rows):
    with p.open('w',newline='',encoding='utf8') as f:
        w=csv.DictWriter(f,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)

def main():
    run=ROOT/'projects/zurgo/results/2026-12-30-b4-n700-matrix'
    assert (run/'complete.json').exists()
    config=json.loads((run/'run.json').read_text())
    variants={v['id']:v for v in config['variants']}
    raw={k:{} for k in variants}; outcomes=Counter()
    for line in (run/'games.jsonl').open():
        r=json.loads(line);k=r['variant'];s=r['seed']
        assert s not in raw[k];raw[k][s]=r;outcomes[r['outcome']]+=1
    valid={'win','loss','draw'}; ref=raw['reference']; selected={}; swaps=[]
    codes={'win':'W','loss':'L','draw':'D'}
    for k,v in variants.items():
        if k=='reference':continue
        seeds=sorted(s for s,r in raw[k].items() if r['outcome'] in valid and ref[s]['outcome'] in valid)[:700]
        assert len(seeds)==700
        selected[k]=seeds
        x=[codes[raw[k][s]['outcome']] for s in seeds]
        y=[codes[ref[s]['outcome']] for s in seeds]
        n,a,b,d,lo,hi,p=paired(x,y)
        swaps.append(dict(id=k,incoming=v['incoming'],outgoing=v['outgoing'],n=n,
            wins=x.count('W'),reference_wins=y.count('W'),wr=100*x.count('W')/n,
            reference_wr=100*y.count('W')/n,delta_pp=d,lo_pp=lo,hi_pp=hi,
            candidate_only=a,reference_only=b,p=p,holm_p=1.0,
            excluded_attempts=len(raw[k])-n))
    running=0
    for i,r in enumerate(sorted(swaps,key=lambda x:x['p'])):
        running=max(running,min(1,(len(swaps)-i)*r['p']));r['holm_p']=running
    # Each reference game counts once, even if shared by nine comparisons.
    refseeds=sorted(set(s for ss in selected.values() for s in ss))
    used=[('reference',s) for s in refseeds]+[(k,s) for k,ss in selected.items() for s in ss]
    data,_=submitted();_,board,lands,extra=load_pool();data.update(extra)
    names=list(dict.fromkeys(variants['reference']['maindeck']+[
        v['incoming'] for v in variants.values() if 'incoming' in v]+['Zurgo Stormrender']))
    stats={n:{m:Counter() for m in ('overall','drawn','played','t4','tutored')} for n in names}
    for k,s in used:
        r=raw[k][s]; deck=set(variants[k]['maindeck'])|{'Zurgo Stormrender'}; win=r['outcome']=='win'
        for n in deck:
            stats[n]['overall']['n']+=1;stats[n]['overall']['wins']+=win
        for m in ('drawn','played','t4','tutored'):
            for n in set(r.get(m,[])) & deck:
                if n=='Zurgo Stormrender' and m in ('drawn','t4'):continue
                stats[n][m]['n']+=1;stats[n][m]['wins']+=win
    rows=[]
    for n in names:
        typ=data[n]['type_line'].split(' // ')[0]
        cat=('Commander' if n=='Zurgo Stormrender' else 'Land' if 'Land' in typ else
             'Mana/Ramp' if n in ('Arcane Signet','Talisman of Conviction','Sol Ring','Dark Ritual',
             'Talisman of Hierarchy','Phyrexian Altar','Phyrexian Tower') else
             'Interaction/Protection' if any(t in typ for t in ('Instant','Sorcery')) else
             'Creature' if 'Creature' in typ else 'Utility')
        r=dict(bracket='B4',card=n,origin='Main' if n in variants['reference']['maindeck'] or n=='Zurgo Stormrender' else 'Testboard',category=cat)
        for m,c in stats[n].items():
            nn=c['n'];w=c['wins'];wr,lo,hi=interval(w,nn)
            r.update({m+'_n':nn,m+'_wins':w,m+'_wr':wr,m+'_lo':lo,m+'_hi':hi})
        rows.append(r)
    for m in ('drawn','played','t4'):
        eligible=sorted((r for r in rows if r[m+'_n']>=20),key=lambda r:-r[m+'_wr'])
        last=None
        for i,r in enumerate(eligible,1):
            if r[m+'_wr']!=last: rank=i;last=r[m+'_wr']
            r[m+'_rank']=rank
    for r in rows:
        ranks=[r.get(m+'_rank') for m in ('drawn','played','t4')]
        for m in ('drawn','played','t4'):r.setdefault(m+'_rank','')
        r['rank_sum']=sum(ranks) if all(isinstance(x,int) for x in ranks) else ''
    rows.sort(key=lambda r:(r['rank_sum']=='' ,r['rank_sum'] if r['rank_sum']!='' else 999,n if False else r['card']))
    table(run/'cards.csv',rows)
    swaps.sort(key=lambda r:-r['delta_pp']);table(run/'swaps.csv',swaps)
    dump(run/'paired_selection.json',dict(reference_seeds=refseeds,variant_seeds=selected))
    dump(run/'summary.json',dict(report_title='Zurgo · B4 · N700 Einzel-Swaps',
        description='Neun unabhängige 1:1-Swaps mit jeweils 700 gültigen Paaren. Kartenwerte aus allen ausgewählten Varianten und einmalig gezählter Referenz.',
        technical_limits=outcomes['technical_limit']+outcomes['limit'], outcomes={'B4 '+k:v for k,v in outcomes.items()},completed=len(used),wins=sum(raw[k][s]['outcome']=='win' for k,s in used)))
    best=swaps[0]
    (run/'analysis.md').write_text('# Auswertung\n\n'
        +f"Beste beobachtete Paarung {best['incoming']} für {best['outgoing']}: {best['delta_pp']:+.2f} Prozentpunkte.\n\n"
        +'Die Intervalle sind gepaarte approximative 95%-Intervalle. Holm-korrigierte p-Werte stehen in swaps.csv. '
        +'Die Kartenwerte sind deskriptiv. Varianten teilen Seeds; Kartenwerte sind dadurch abhängig. '
        +'Drawn und T4 folgen dem bestehenden Spielprotokoll, Tutorzugriffe separat. Technische Limits sind ausgeschlossen. '
        +'Die ersten 700 gültigen Paare je Variante wurden ausgewählt. Einzelne Referenzspiele werden in der Kartentabelle einmal gezählt.\n\n'
        +'Empfehlung: Die besten positiven Einzel-Swaps bei überlappenden Intervallen zuerst mit einer unabhängigen Stichprobe bestätigen. Keine automatische Übernahme.\n')
    (run/'sources.csv').write_text('bracket,card,origin,source,n,wr\n')
    (run/'composition.csv').write_text('bracket,metric,count,n,wr\n')
    dump(run/'selection.json',dict(type='nine independent swaps',reference='Arcane Signet, 36 lands',pairs=700))
    page=render_run(run,'B4')
    import html
    cols=[('incoming','Rein'),('outgoing','Raus'),('wr','Deck WR %'),('reference_wr','Referenz %'),('delta_pp','Δ pp'),('lo_pp','95% unten'),('hi_pp','95% oben'),('holm_p','Holm p')]
    extrahtml='<h2>Einzel-Swaps</h2><p><a href="swaps.csv">Swap-Daten</a></p><table><thead><tr>'+''.join('<th>'+label+'</th>' for _,label in cols)+'</tr></thead><tbody>'
    for r in swaps:
        extrahtml+='<tr>'+''.join('<td>'+html.escape(f'{r[k]:.3f}' if isinstance(r[k],float) else str(r[k]))+'</td>' for k,_ in cols)+'</tr>'
    extrahtml+='</tbody></table>'
    page=page.replace('</body>',extrahtml+'</body>')
    (run/'report.html').write_text(page)
    print(json.dumps(swaps,indent=2));print('outcomes',dict(outcomes),'reference seeds',len(refseeds))
if __name__=='__main__':main()
