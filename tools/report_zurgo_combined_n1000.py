"""Report the confirmed Zurgo combined build against its paired reference."""
import json
import math
import sys
from collections import Counter
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(ROOT),str(ROOT/'tools')]
from render_report_shell import render_run
from report_zurgo_n700 import interval, table, dump
from report_zurgo_b4_grid import paired
from projects.zurgo.review_adapter import submitted
from projects.zurgo.sideboard_preflight import load_pool

def main():
    run=ROOT/'projects/zurgo/results/2026-12-30-b4-combined-n1000'
    assert (run/'complete.json').exists()
    cfg=json.loads((run/'run.json').read_text())
    raw={k:{} for k in cfg['variants']}; outcomes=Counter()
    for line in (run/'games.jsonl').open():
        r=json.loads(line);k=r['variant'];s=r['seed']
        assert s not in raw[k]
        raw[k][s]=r;outcomes[r['outcome']]+=1
    valid={'win','loss','draw'}
    seeds=sorted(s for s,r in raw['reference'].items() if r['outcome'] in valid and
                 raw['combined'].get(s,{}).get('outcome') in valid)[:1000]
    assert len(seeds)==1000
    codes={'win':'W','loss':'L','draw':'D'}
    x=[codes[raw['combined'][s]['outcome']] for s in seeds]
    y=[codes[raw['reference'][s]['outcome']] for s in seeds]
    n,a,b,d,lo,hi,p=paired(x,y)
    comparison=dict(n=n,reference_wins=y.count('W'),combined_wins=x.count('W'),
        reference_wr=100*y.count('W')/n,combined_wr=100*x.count('W')/n,
        delta_pp=d,lo_pp=lo,hi_pp=hi,p=p,combined_only=a,reference_only=b)
    data,_=submitted();_,_,_,extra=load_pool();data.update(extra)
    ref=cfg['variants']['reference']['maindeck']; new=cfg['variants']['combined']['maindeck']
    names=list(dict.fromkeys(new+ref+['Zurgo Stormrender']))
    stats={n:{m:Counter() for m in ('overall','drawn','played','t4','tutored')} for n in names}
    for k in raw:
        deck=set(cfg['variants'][k]['maindeck'])|{'Zurgo Stormrender'}
        for s in seeds:
            r=raw[k][s];win=r['outcome']=='win'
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
        r=dict(bracket='B4',card=n,origin='Main' if n in new or n=='Zurgo Stormrender' else 'Reference only',category=cat)
        for m,c in stats[n].items():
            nn=c['n'];w=c['wins'];wr,lo,hi=interval(w,nn)
            r.update({m+'_n':nn,m+'_wins':w,m+'_wr':wr,m+'_lo':lo,m+'_hi':hi})
        rows.append(r)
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
    rows.sort(key=lambda r:(r['rank_sum']=='' ,r['rank_sum'] or 999,r['card']))
    table(run/'cards.csv',rows)
    dump(run/'comparison.json',comparison)
    dump(run/'paired_selection.json',dict(seeds=seeds))
    dump(run/'summary.json',dict(report_title='Zurgo · B4 · Kombination N1000',
         description='Blade Historian für Mayhem Devil und Talisman of Conviction für Yawgmoth. Kartenwerte aus beiden gepaarten Decks, jeweils nur bei Anwesenheit im Startdeck.',
         technical_limits=outcomes['technical_limit']+outcomes['limit'],
         outcomes={'B4 '+k:v for k,v in outcomes.items()},completed=2000))
    (run/'sources.csv').write_text('bracket,card,origin,source,n,wr\n')
    (run/'composition.csv').write_text('bracket,metric,count,n,wr\n')
    dump(run/'selection.json',dict(reference_hash=cfg['hashes']['reference'],combined_hash=cfg['hashes']['combined'],swaps=cfg['swaps']))
    (run/'analysis.md').write_text(f"""# Zurgo B4 · Kombination N1000

Blade Historian ersetzt Mayhem Devil, Talisman of Conviction ersetzt Yawgmoth.
36 Länder, Arcane Signet bleibt enthalten.

Referenz {y.count('W')}/1000 ({comparison['reference_wr']:.2f}%), Kombination {x.count('W')}/1000 ({comparison['combined_wr']:.2f}%).
Gepaarte Differenz {d:+.2f} Prozentpunkte, approximatives 95%-Intervall [{comparison['lo_pp']:+.2f}, {comparison['hi_pp']:+.2f}].
Nur Kombination gewinnt: {a}. Nur Referenz gewinnt: {b}. Exakter zweiseitiger Test p={p:.4f}.

Die ersten 1'000 gültigen Paare wurden ausgewertet. Limits und überschüssige gültige Spiele sind ausgeschlossen.
Die Kartenmetriken umfassen beide Decks bei Anwesenheit der Karte. Gemeinsame Seeds machen Beobachtungen abhängig.
Die Kombination erlaubt keine getrennte kausale Zuordnung der beiden Änderungen.
""")
    page=render_run(run,'B4')
    import html
    box='<h2>Gepaarter Deckvergleich</h2><p><a href="comparison.json">Vergleichsdaten</a></p><p>'+html.escape((run/'analysis.md').read_text()).replace('\n','<br>')+'</p>'
    page=page.replace('</body>',box+'</body>')
    (run/'report.html').write_text(page)
    print(json.dumps(dict(comparison=comparison,outcomes=outcomes,attempts={k:len(v) for k,v in raw.items()}),indent=2))
if __name__=='__main__':main()
