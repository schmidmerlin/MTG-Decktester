"""Render the recorded Zurgo GC selection; never starts games."""
import csv
from collections import Counter, defaultdict
import gzip
import json
from pathlib import Path
import sys
import html
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from projects.zurgo.report_gc_finalists import wilson, read
from projects.zurgo.run_gc_finalists import VALID, N, plan
from projects.zurgo.review_adapter import submitted
from projects.zurgo.gc_black_rules import imperial_data
from projects.zurgo.sideboard_preflight import load_pool
from projects.zurgo.run_b3_presence import is_land
from tools.render_report_shell import render_run

def write_csv(path, rows, fields=None):
    with path.open('w', encoding='utf8', newline='') as f:
        w=csv.DictWriter(f,fieldnames=fields or list(rows[0]))
        w.writeheader(); w.writerows(rows)

def main():
    folder=ROOT/'projects/zurgo/results'
    a=folder/'2026-12-31-b4-gc-finalists'
    b=folder/'2026-12-31-b4-gc-black'
    out=folder/'2026-12-31-b4-gc-selection'
    out.mkdir(exist_ok=True)
    deck, _, _, _=plan()
    arms=json.loads((a/'plan.json').read_text())['candidates']+json.loads((b/'plan.json').read_text())['candidates']
    ref=read(a,'reference')
    data,_=submitted();data.update(load_pool()[3]);data['Imperial Seal']=imperial_data()
    metrics=('overall','drawn','played','t4','tutored')
    stats=defaultdict(lambda: {m:Counter() for m in metrics})
    sources=defaultdict(Counter)
    comparisons=[]
    outcomes=Counter()
    for arm in ['reference',*arms]:
        rows=ref if arm=='reference' else read(a if arm in json.loads((a/'plan.json').read_text())['candidates'] else b,arm)
        pairs=[(r,s) for r,s in zip(rows,ref) if r['outcome'] in VALID and s['outcome'] in VALID][:N]
        assert len(pairs)==N
        diff=[int(r['outcome']=='win')-int(s['outcome']=='win') for r,s in pairs]
        d=sum(diff)/N
        se=(sum((x-d)**2 for x in diff)/(N-1)/N)**.5
        if arm!='reference':
            comparisons.append(dict(card=arm,n=N,wins=sum(r['outcome']=='win' for r,s in pairs),
                drawn_wins=sum(r['outcome']=='win' and arm in r['drawn'] for r,s in pairs),
                drawn_n=sum(arm in r['drawn'] for r,s in pairs),
                played_wins=sum(r['outcome']=='win' and arm in r['played'] for r,s in pairs),
                played_n=sum(arm in r['played'] for r,s in pairs),
                t4_wins=sum(r['outcome']=='win' and arm in r['t4'] for r,s in pairs),
                t4_n=sum(arm in r['t4'] for r,s in pairs),
                delta_pp=100*d,lo_pp=100*(d-1.96*se),hi_pp=100*(d+1.96*se)))
        for r,_ in pairs:
            win=int(r['outcome']=='win');outcomes[r['outcome']]+=1
            present=set(deck)|{'Zurgo Stormrender'}
            if arm!='reference':
                present.discard(r['cut']);present.add(arm)
            for n in present: stats[n]['overall'].update(n=1,wins=win)
            for m in metrics[1:]:
                for n in set(r.get(m,[])) & present:
                    stats[n][m].update(n=1,wins=win)
            for t in r.get('tutor_access',[]):
                n=t['card'].rsplit('#',1)[0]
                sources[(n,t['source'])].update(n=1,wins=win)
    cards=[]
    for n,mm in stats.items():
        typ=data.get(n,{}).get('type_line','')
        cat=('Commander' if n=='Zurgo Stormrender' else 'Land' if n in data and is_land(n,data)
             else 'Mana/Ramp' if n in ('Sol Ring','Arcane Signet','Dark Ritual','Talisman of Conviction','Talisman of Hierarchy',"Jeska's Will")
             else 'Interaction/Protection' if any(t in typ for t in ('Instant','Sorcery'))
             else 'Creature' if 'Creature' in typ else 'Utility')
        row=dict(bracket='B4',card=n,origin='GC candidate' if n in arms else 'Main',category=cat)
        for m,c in mm.items():
            w,k=c['wins'],c['n'];lo,hi=wilson(w,k)
            row.update({m+'_n':k,m+'_wins':w,m+'_wr':100*w/k if k else '',m+'_lo':lo,m+'_hi':hi})
        cards.append(row)
    for m in ('drawn','played','t4'):
        ranked=sorted((r for r in cards if r[m+'_n']>=20),key=lambda r:-r[m+'_wr'])
        last=None
        for i,r in enumerate(ranked,1):
            if r[m+'_wr']!=last: rank,last=i,r[m+'_wr']
            r[m+'_rank']=rank
    for r in cards:
        ranks=[r.setdefault(m+'_rank','') for m in ('drawn','played','t4')]
        r['rank_sum']=sum(ranks) if all(isinstance(x,int) for x in ranks) else ''
    # Rank columns are added later, so use the union of keys for CSV.
    fields=list(dict.fromkeys(k for r in cards for k in r))
    write_csv(out/'cards.csv',cards,fields)
    write_csv(out/'candidates.csv',sorted(comparisons,key=lambda r:-(r['drawn_wins']/r['drawn_n'] if r['drawn_n'] else 0)))
    src=[dict(bracket='B4',card=n,origin='Tutor',source=s,n=c['n'],wr=100*c['wins']/c['n']) for (n,s),c in sources.items()]
    write_csv(out/'sources.csv',src,['bracket','card','origin','source','n','wr'])
    write_csv(out/'composition.csv',[],['bracket','metric','count','n','wr'])
    (out/'selection.json').write_text(json.dumps(dict(candidates=arms,n=N,reference='b4-36-land-revert',
        protected='Top 20 Drawn and Teferi’s Protection',seed=8420000000,
        sources=['2026-12-31-b4-gc-finalists','2026-12-31-b4-gc-black']),indent=2,ensure_ascii=False)+'\n')
    summary=dict(report_title='Zurgo B4 · GC-Auswahl',description='Sieben Kandidaten, je 300 gültige gepaarte Partien.',
                 completed=sum(outcomes.values()),wins=outcomes['win'],outcomes=dict(outcomes),technical_limits=0,errors=0)
    (out/'summary.json').write_text(json.dumps(summary,indent=2,ensure_ascii=False)+'\n')
    (out/'analysis.md').write_text('''# Zurgo B4 – GC-Auswahl

Sieben Kandidaten, je 300 gültige Paare mit gemeinsamer Referenz.
Je Partie ein zufälliger Nichtland-Cut. Top 20 und Teferi's Protection
bleiben geschützt. 320 Versuche pro Arm wurden gespeichert, die ersten
300 gültigen Paare ausgewertet. Insgesamt 2'560 simulierte Partien,
davon 2'400 für die gemeinsame Auswertung. Die übrigen 160 sind in den
Rohdaten erhalten.

Empfehlung für die zwei freien Slots ist Jeska's Will und Bolas's Citadel.
Bolas hat nur 43 natürliche Zugriffe und 12 Plays. Die Rangfolge ist
vorläufig. Alle gepaarten Deck-Delta-Intervalle enthalten null. Die
beiden Karten wurden noch nicht zusammen getestet. Die Deckliste bleibt
unverändert. BlackTutorPilot ergänzt nur Imperial Seal.

Die ursprünglichen Laufpläne und Rohdaten stehen in den beiden
Quellordnern unter projects/zurgo/results. Die vollständige gemeinsame
Kartenliste umfasst alle Karten der Referenz und Kandidaten. Tutorzugriffe
sind separat erfasst. Die Karten-WR ist eine bedingte Beobachtung.
''')
    extra='<p><a href="candidates.csv">GC-Vergleich</a> · <a href="analysis.md">Analyse</a></p>'
    extra+='<h2>GC-Kandidaten</h2><table><thead><tr>'+''.join('<th>'+html.escape(k)+'</th>' for k in comparisons[0])+'</tr></thead><tbody>'
    for r in comparisons:
        extra+='<tr>'+''.join('<td>'+html.escape(str(round(v,2) if isinstance(v,float) else v))+'</td>' for v in r.values())+'</tr>'
    extra+='</tbody></table><p>Delta in Prozentpunkten, gepaart gegen die Referenz. Karten-WR mit kleinem N sind unsicher.</p>'
    (out/'report.html').write_text(render_run(out,'B4',title=summary['report_title'],description=summary['description']).replace('</body>',extra+'</body>'))
if __name__=='__main__': main()
