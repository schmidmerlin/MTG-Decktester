"""Report independent baseline and swap-only card metrics without simulation."""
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
from projects.zurgo.run_seven_randomswap import IN, VALID
from projects.zurgo.review_adapter import submitted
from projects.zurgo.sideboard_preflight import load_pool
from projects.zurgo.run_b3_presence import is_land
from report_zurgo_n700 import interval
from report_zurgo_land_shortlist import table
from render_report_shell import render_run


def read(path):
    with gzip.open(path,'rt',encoding='utf8') as f:return [json.loads(l) for l in f]


def main():
    p=argparse.ArgumentParser();p.add_argument('--run',type=Path,required=True)
    a=p.parse_args();run=a.run
    manifest=json.loads((run/'manifest.json').read_text())
    baseline=read(run/'baseline.jsonl.gz');swaps=read(run/'swaps.jsonl.gz')
    assert sum(g['outcome'] in VALID for g in baseline)==300
    assert sum(g['outcome'] in VALID for g in swaps)==700
    base=json.loads(BASE.read_text())['maindeck']
    data,_=submitted();data.update(load_pool()[3])
    arms={v['id']:v for v in manifest['variants']}
    decks={k:(set(base)-set(v['outgoing']))|set(v['incoming'])|{'Zurgo Stormrender'} for k,v in arms.items()}
    deck_lists={}
    for k,v in arms.items():
        replacement=dict(zip(v['outgoing'],v['incoming']))
        deck_lists[k]=[replacement.get(n,n) for n in base]
    names=list(dict.fromkeys(['Zurgo Stormrender',*base,*IN]))
    metrics=('overall','drawn','played','t4','tutored')
    def fresh():
        return {n:{m:Counter() for m in metrics} for n in names}
    def tally(stats,g,present):
        win=int(g['outcome']=='win')
        for n in present:stats[n]['overall'].update(n=1,wins=win)
        for m in metrics[1:]:
            for n in set(g.get(m,())) & present:
                if n=='Zurgo Stormrender' and m in ('drawn','t4'):continue
                stats[n][m].update(n=1,wins=win)
    st,bst=fresh(),fresh()
    presence={n:{s:Counter() for s in ('in','out')} for n in names}
    for g in baseline:
        if g['outcome'] in VALID:tally(bst,g,set(base)|{'Zurgo Stormrender'})
    for g in swaps:
        if g['outcome'] not in VALID:continue
        present=decks[g['variant']]
        tally(st,g,present)
        for n in names:
            presence[n]['in' if n in present else 'out'].update(n=1,wins=int(g['outcome']=='win'))
    def rows(stats,with_presence=False):
        result=[]
        for n in names:
            typ=data[n]['type_line'].split(' // ')[0]
            cat=('Commander' if n=='Zurgo Stormrender' else 'Land' if is_land(n,data) else
                'Mana/Ramp' if n in ('Sol Ring','Arcane Signet','Talisman of Conviction','Talisman of Hierarchy',
                                     'Dark Ritual','Jeska\'s Will','Simian Spirit Guide') else
                'Interaction/Protection' if any(t in typ for t in ('Instant','Sorcery')) else
                'Creature' if 'Creature' in typ else 'Utility')
            r=dict(bracket='B4',card=n,origin='Testboard' if n in IN else 'Main',category=cat)
            for m,c in stats[n].items():
                count,w=c['n'],c['wins'];wr,lo,hi=interval(w,count)
                r.update({m+'_n':count,m+'_wins':w,m+'_wr':wr,m+'_lo':lo,m+'_hi':hi})
            if with_presence:
                for side,c in presence[n].items():
                    r[side+'_n']=c['n'];r[side+'_wins']=c['wins']
                i,o=presence[n]['in'],presence[n]['out']
                r['presence_delta_pp']=100*(i['wins']/i['n']-o['wins']/o['n']) if i['n'] and o['n'] else ''
            result.append(r)
        for m in ('drawn','played','t4'):
            eligible=sorted((r for r in result if r[m+'_n']>=20),key=lambda r:-r[m+'_wr'])
            last=None
            for i,r in enumerate(eligible,1):
                if r[m+'_wr']!=last:rank,last=i,r[m+'_wr']
                r[m+'_rank']=rank
        for r in result:
            ranks=[r.setdefault(m+'_rank','') for m in ('drawn','played','t4')]
            r['rank_sum']=sum(ranks) if all(isinstance(x,int) for x in ranks) else ''
        result.sort(key=lambda r:(r['rank_sum']=='',r['rank_sum'] or 9999,r['card']))
        return result
    cards=rows(st,True);basecards=rows(bst)
    table(run/'cards.csv',cards)
    table(run/'baseline-cards.csv',basecards)
    by={r['card']:r for r in cards}
    candidate=[]
    for n in IN:
        r=by[n]
        assert r['overall_n']==300
        candidate.append({k:v for k,v in r.items() if k=='card' or k.startswith(
            ('drawn_','played_','t4_','in_','out_','presence_'))})
    candidate.sort(key=lambda r:-r['drawn_wr'] if r['drawn_n'] else 1)
    table(run/'candidates.csv',candidate)
    composition=[]
    for metric in ('Land','Mana/Ramp','Creature'):
        counts=Counter()
        for g in swaps:
            if g['outcome'] not in VALID:continue
            deck=deck_lists[g['variant']]
            if metric=='Land':count=sum(is_land(n,data) for n in deck)
            elif metric=='Creature':count=sum('Creature' in data[n]['type_line'].split(' // ')[0] for n in deck)
            else:count=sum(n in ('Sol Ring','Arcane Signet','Talisman of Conviction','Talisman of Hierarchy',
                                  'Dark Ritual',"Jeska's Will",'Simian Spirit Guide','Smothering Tithe') for n in deck)
            counts[count]+=1
        # Composition counts are descriptive; outcome breakdown is recorded below.
        for count in sorted(counts):
            subset=[]
            for g in swaps:
                if g['outcome'] not in VALID:continue
                deck=deck_lists[g['variant']]
                value=(sum(is_land(n,data) for n in deck) if metric=='Land' else
                    sum('Creature' in data[n]['type_line'].split(' // ')[0] for n in deck) if metric=='Creature' else
                    sum(n in ('Sol Ring','Arcane Signet','Talisman of Conviction','Talisman of Hierarchy',
                        'Dark Ritual',"Jeska's Will",'Simian Spirit Guide','Smothering Tithe') for n in deck))
                if value==count:subset.append(g)
            composition.append(dict(bracket='B4',metric=metric,count=count,n=len(subset),
                wr=100*sum(g['outcome']=='win' for g in subset)/len(subset)))
    table(run/'composition.csv',composition)
    (run/'sources.csv').write_text('bracket,card,origin,source,n,wr\n')
    (run/'selection.json').write_text(json.dumps(manifest['variants'],indent=2,ensure_ascii=False)+'\n')
    so=Counter(g['outcome'] for g in swaps);bo=Counter(g['outcome'] for g in baseline)
    summary=dict(report_title='Zurgo B4 – balancierter Randomswap',
        description='700 gültige Swap-Partien. Kartenwerte stammen ausschliesslich aus den Swap-Partien. Die unabhängige Baseline wird separat ausgewiesen.',
        completed=700,wins=so['win'],outcomes={'B4 '+k:v for k,v in so.items()},
        technical_limits=so['technical_limit']+so['limit'],
        baseline=dict(outcomes=dict(bo),valid=300,wr=100*bo['win']/300),
        total_attempts=len(swaps)+len(baseline))
    (run/'summary.json').write_text(json.dumps(summary,indent=2,ensure_ascii=False)+'\n')
    page=render_run(run,'B4')
    e=html.escape
    extra='<h2>Sieben IN-Kandidaten</h2><p>Nach Drawn-WR sortiert. Jede Karte war in 300 Swap-Decks enthalten. Die WR bezieht sich auf tatsächliche Zugriffe.</p>'
    extra+='<p><a href="candidates.csv">Kandidaten und Präsenzwerte</a> · <a href="baseline-cards.csv">Separate Baseline-Kartenwerte</a> · <a href="analysis.md">Einordnung</a></p>'
    extra+='<table id="seven"><thead><tr>'+''.join('<th tabindex="0">'+x+'</th>' for x in
        ('Karte','Drawn WR / N','Played WR / N','T4 WR / N','Präsenz-Δ pp'))+'</tr></thead><tbody>'
    for r in candidate:
        def metric(m):return f"{r[m+'_wr']:.2f}% / {r[m+'_n']}" if r[m+'_n'] else '–'
        vals=[r['card'],metric('drawn'),metric('played'),metric('t4'),f"{r['presence_delta_pp']:+.2f}"]
        extra+='<tr>'+''.join('<td>'+e(str(x))+'</td>' for x in vals)+'</tr>'
    extra+='</tbody></table><h2>Unabhängige Baseline</h2><p>'+f"300 gültige Partien, {bo['win']} Siege, {100*bo['win']/300:.2f}% WR. Keine dieser Partien fliesst in die Swap-Kartenwerte ein.</p>"
    extra+='<p>Präsenz-Δ ist die Deck-WR bei enthaltener minus nicht enthaltener Karte innerhalb der Swap-Kohorte. Die übrigen Karten wechseln mit. Die Werte sind explorativ.</p>'
    extra+='''<script>document.querySelectorAll('#seven th').forEach(th=>th.onclick=()=>{let b=document.querySelector('#seven tbody'),i=th.cellIndex,d=th.dataset.dir==='1'?-1:1;th.dataset.dir=d;[...b.rows].sort((a,c)=>{let x=a.cells[i].textContent,y=c.cells[i].textContent;return d*(i?parseFloat(x)-parseFloat(y):x.localeCompare(y))}).forEach(r=>b.append(r))})</script>'''
    (run/'report.html').write_text(page.replace('</body>',extra+'</body>'))
    (run/'analysis.md').write_text(f"""# Zurgo B4 – Randomswap

Unabhängige Baseline zuerst mit 300 gültigen Spielen. Danach 700 gültige Swap-Spiele in 21 Varianten mit je drei zufälligen IN und OUT. Jede der sieben IN-Karten war genau 300-mal im Startdeck. Alle 63 Nichtlandkarten wurden einmal als OUT ausgewählt. 36 Länder und Commander blieben geschützt.

Die Kartenwerte, Ränge und Präsenzdifferenzen im Hauptbericht verwenden ausschliesslich die Swap-Kohorte. Die Baseline steht separat in baseline-cards.csv und summary.json. Baseline {bo['win']}/300 Siege. Swap {so['win']}/700 Siege. Versuche inklusive technischer Limits {len(baseline)+len(swaps)}. Technische Ergebnisse sind aus WR-Nennern ausgeschlossen.

Drawn ist das primäre Signal. Played und T4 ergänzen es. Die Präsenzdifferenz vergleicht unterschiedliche Deckzusammensetzungen und erlaubt keine isolierte Kausalinterpretation. Die Wilson-Intervalle sind deskriptiv. Nur etwa 50 natürliche Zugriffe je IN sind zu erwarten. Die Daten liefern Hypothesen für gezielte Einzeltausche. Die Hauptliste bleibt unverändert.
""",encoding='utf8')
    for r in candidate:
        print(r['card'], 'drawn',r['drawn_wins'],r['drawn_n'],round(r['drawn_wr'],2),
              'played',round(r['played_wr'],2),r['played_n'],'t4',round(r['t4_wr'],2),r['t4_n'])
    print('baseline',dict(bo),'swaps',dict(so))


if __name__=='__main__':main()
