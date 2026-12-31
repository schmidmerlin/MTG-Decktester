"""Rebuild the report using card observations from all recorded compatible games."""
import argparse
from collections import Counter
import csv
import gzip
import html
import json
from pathlib import Path
import sys

ROOT=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(ROOT),str(ROOT/'tools')]
from projects.zurgo.run_land_shortlist import BASE
from projects.zurgo.review_adapter import submitted
from projects.zurgo.sideboard_preflight import load_pool
from projects.zurgo.witch_enchanter_rules import WITCH,FELL
from report_zurgo_n700 import interval
from report_zurgo_land_shortlist import table
from render_report_shell import render_run

VALID={'win','loss','draw'}
METRICS=('overall','drawn','played','t4','tutored')


def read(path):
    with gzip.open(path,'rt',encoding='utf8') as f:
        return [json.loads(l) for l in f]


def main():
    p=argparse.ArgumentParser()
    p.add_argument('--run',type=Path,required=True)
    p.add_argument('--out',type=Path,required=True)
    a=p.parse_args();src=a.run;out=a.out
    out.mkdir(parents=True,exist_ok=False)
    base=json.loads(BASE.read_text())['maindeck']
    plan=json.loads((ROOT/'projects/zurgo/experiments/b4-conqueror-swap-plan/plan.json').read_text())
    swaps=json.loads((src/'summary.json').read_text())['variants']
    data,_=submitted();data.update(load_pool()[3])
    data.update(json.loads((ROOT/'projects/zurgo/experiments/b4-gc-explore/oracle.json').read_text()))
    data.update(json.loads((ROOT/'projects/zurgo/experiments/b4-witch-enchanter.json').read_text()))
    ref=read(src/'reference.jsonl.gz')+read(src/'reference-extra.jsonl.gz')
    refmap={r['index']:r for r in ref if r['outcome'] in VALID}
    decks={'reference':base,'witch':[WITCH if n==FELL else n for n in base]}
    for s in swaps[1:]:
        decks[s['id']]=[s['incoming'] if n==s['outgoing'] else n for n in base]
    names=list(dict.fromkeys(['Zurgo Stormrender',*base,*[s['incoming'] for s in swaps]]))
    stats={n:{m:Counter() for m in METRICS} for n in names}
    outcomes=Counter();signals=[]
    for id,deck in decks.items():
        raw=ref if id=='reference' else read(src/(id+'.jsonl.gz'))
        present=set(deck)|{'Zurgo Stormrender'}
        good=[g for g in raw if g['outcome'] in VALID]
        outcomes.update(g['outcome'] for g in raw)
        for g in good:
            win=int(g['outcome']=='win')
            for n in present:
                stats[n]['overall'].update(n=1,wins=win)
            for m in METRICS[1:]:
                for n in set(g.get(m,())) & present:
                    if n=='Zurgo Stormrender' and m in ('drawn','t4'):continue
                    stats[n][m].update(n=1,wins=win)
        if id=='reference':continue
        s=next(s for s in swaps if s['id']==id)
        paired=[(g,refmap[g['index']]) for g in good]
        assert len(paired)==300
        row=dict(incoming=s['incoming'],outgoing=s['outgoing'],pairs=len(paired))
        for m in ('drawn','played','t4'):
            for side,key,idx in [('in',s['incoming'],0),('out',s['outgoing'],1)]:
                subset=[pair[idx] for pair in paired if key in pair[idx].get(m,())]
                n=len(subset);w=sum(g['outcome']=='win' for g in subset)
                row.update({f'{m}_{side}_n':n,f'{m}_{side}_wins':w,
                            f'{m}_{side}_wr':100*w/n if n else ''})
            x,y=row[m+'_in_wr'],row[m+'_out_wr']
            row[m+'_diff_pp']=x-y if x!='' and y!='' else ''
        signals.append(row)
    cards=[]
    for n in names:
        typ=data[n]['type_line'].split(' // ')[0]
        cat=('Commander' if n=='Zurgo Stormrender' else 'Land' if 'Land' in typ or n in (FELL,WITCH,'Malakir Rebirth // Malakir Mire')
             else 'Mana/Ramp' if n in ('Sol Ring','Arcane Signet','Talisman of Conviction','Talisman of Hierarchy','Dark Ritual','Phyrexian Altar')
             else 'Interaction/Protection' if any(t in typ for t in ('Instant','Sorcery'))
             else 'Creature' if 'Creature' in typ else 'Utility')
        r=dict(bracket='B4',card=n,origin='Main' if n in base or n=='Zurgo Stormrender' else 'Testboard',category=cat)
        for m,c in stats[n].items():
            w=c['wins'];total=c['n'];wr,lo,hi=interval(w,total)
            r.update({m+'_n':total,m+'_wins':w,m+'_wr':wr,m+'_lo':lo,m+'_hi':hi})
        cards.append(r)
    for m in ('drawn','played','t4'):
        eligible=sorted((r for r in cards if r[m+'_n']>=20),key=lambda r:-r[m+'_wr'])
        last=None
        for i,r in enumerate(eligible,1):
            if r[m+'_wr']!=last:rank,last=i,r[m+'_wr']
            r[m+'_rank']=rank
    for r in cards:
        ranks=[r.setdefault(m+'_rank','') for m in ('drawn','played','t4')]
        r['rank_sum']=sum(ranks) if all(isinstance(x,int) for x in ranks) else ''
    cards.sort(key=lambda r:(r['rank_sum']=='',r['rank_sum'] or 9999,r['card']))
    table(out/'cards.csv',cards)
    signals.sort(key=lambda r:(r['drawn_diff_pp']=='',-float(r['drawn_diff_pp'] or 0)))
    table(out/'swap-card-signals.csv',signals)
    for file,header in [('sources.csv','bracket,card,origin,source,n,wr\n'),
                        ('composition.csv','bracket,metric,count,n,wr\n')]:
        (out/file).write_text(header)
    def dump(file,obj):(out/file).write_text(json.dumps(obj,indent=2,ensure_ascii=False)+'\n')
    dump('selection.json',dict(reference=str(BASE.relative_to(ROOT)),variants=swaps and [
        {k:s[k] for k in ('id','incoming','outgoing')} for s in swaps]))
    dump('summary.json',dict(report_title='Zurgo B4 – Kartenvergleich korrigiert',
        description='Alle aufgezeichneten gültigen Spiele der kompatiblen B4-Kohorte. Drawn, Played und T4 je Karte; Referenz einmal gezählt. Varianten teilen Seeds und sind nicht unabhängig.',
        completed=sum(outcomes[k] for k in VALID),wins=outcomes['win'],
        outcomes={'B4 '+k:v for k,v in outcomes.items()},
        technical_limits=outcomes['limit']+outcomes['technical_limit']))
    page=render_run(out,'B4')
    def fmt(r,m,side):
        n=r[m+'_'+side+'_n'];v=r[m+'_'+side+'_wr']
        return f'{v:.2f}% (N={n})' if n else '–'
    e=html.escape
    extra='<h2>Einzeltausche nach Drawn-WR</h2><p>IN und OUT jeweils nur bei natürlichem Zugriff. OUT stammt aus der gepaarten Referenz. Kleine N sind unsicher; die bedingten WR sind keine kausalen Effekte.</p>'
    extra+='<p><a href="swap-card-signals.csv">Alle Kartenvergleiche</a> · <a href="analysis.md">Einordnung</a></p>'
    extra+='<table id="signals"><thead><tr>'+''.join('<th tabindex="0">'+v+'</th>' for v in
            ('IN','OUT','Drawn IN','Drawn OUT','Δ Drawn pp','Played IN','Played OUT','T4 IN','T4 OUT'))+'</tr></thead><tbody>'
    for r in signals:
        vals=[r['incoming'],r['outgoing'],fmt(r,'drawn','in'),fmt(r,'drawn','out'),
              f"{r['drawn_diff_pp']:+.2f}" if r['drawn_diff_pp']!='' else '–',
              fmt(r,'played','in'),fmt(r,'played','out'),fmt(r,'t4','in'),fmt(r,'t4','out')]
        extra+='<tr>'+''.join('<td>'+e(str(v))+'</td>' for v in vals)+'</tr>'
    extra+='''</tbody></table><script>document.querySelectorAll('#signals th').forEach(th=>th.onclick=()=>{let b=document.querySelector('#signals tbody'),i=th.cellIndex,d=th.dataset.dir==='1'?-1:1;th.dataset.dir=d;[...b.rows].sort((a,c)=>{let x=a.cells[i].textContent,y=c.cells[i].textContent;return d*(i===4&&x!=='–'&&y!=='–'?parseFloat(x)-parseFloat(y):x.localeCompare(y))}).forEach(r=>b.append(r))})</script>'''
    (out/'report.html').write_text(page.replace('</body>',extra+'</body>'))
    (out/'analysis.md').write_text("""# Korrigierte Auswertung

Dieser Bericht ersetzt die Darstellung des vorherigen Reports. Die gemeinsame Tabelle aggregiert alle gültigen Spiele mit der jeweiligen Karte im Startdeck. Die unveränderte Referenz und ihre Erweiterung zählen jeweils einmal. Die Einzelvergleiche nutzen nur die gepaarten gültigen Spiele des jeweiligen Tauschs.

Drawn ist das primäre Signal. Played und T4 ergänzen die Sicht. Die bedingten Siegquoten sind durch Spielverlauf und Pilotentscheidungen beeinflusst. Wiederverwendete Seeds und Karten in mehreren Varianten machen Beobachtungen abhängig. Wilson-Intervalle im Karteninspektor sind nominale, deskriptive Intervalle. Kleine Stichproben erlauben keine sichere Rangfolge. Deck-WR wird nicht zur Swap-Empfehlung verwendet.

Es wurden keine neuen Simulationen gestartet. Die Rohdaten und ursprünglichen Testparameter bleiben im ursprünglichen Ergebnisordner erhalten.
""")
    print('Karten',len(cards),'Spiele',dict(outcomes))
    for r in signals:print(r['incoming'],r['outgoing'],r['drawn_in_n'],r['drawn_out_n'],r['drawn_diff_pp'])


if __name__=='__main__':main()
