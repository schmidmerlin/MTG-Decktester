"""Prepare the standard report view from recorded marked-cut aggregates."""
import csv
import html
import json
from pathlib import Path
import sys
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
sys.path.insert(0,str(ROOT/'tools'))
from projects.zurgo.review_adapter import submitted
from projects.zurgo.sideboard_preflight import load_pool
from projects.zurgo.gc_black_rules import imperial_data
from projects.zurgo.tutor_review_rules import intent_data
from projects.zurgo.run_b3_presence import is_land
from render_report_shell import render_run

def read(p):
    with p.open(newline='',encoding='utf8') as f:return list(csv.DictReader(f))

def write(p,rows,fields):
    with p.open('w',newline='',encoding='utf8') as f:
        w=csv.DictWriter(f,fieldnames=fields,extrasaction='ignore',lineterminator='\n');w.writeheader();w.writerows(rows)

def main(folder):
    data,_=submitted();data.update(load_pool()[3]);data['Imperial Seal']=imperial_data()
    data['Diabolic Intent']=intent_data()
    manifest=json.loads((folder/'manifest.json').read_text())
    cards=read(folder/'cards.csv')
    # Preserve the raw aggregate columns and add standard report columns.
    for r in cards:
        n=r['card']; typ=data.get(n,{}).get('type_line','')
        cat=('Commander' if n=='Zurgo Stormrender' else 'Land' if n in data and is_land(n,data)
             else 'Interaction/Protection' if any(t in typ for t in ('Instant','Sorcery'))
             else 'Creature' if 'Creature' in typ else 'Utility')
        if n in ('Sol Ring','Arcane Signet','Dark Ritual','Talisman of Conviction','Talisman of Hierarchy',"Jeska's Will"):
            cat='Mana/Ramp'
        r.update(bracket='B4',origin='Testboard' if n in manifest['tutors'] else 'Main',category=cat)
    for m in ('drawn','played','t4'):
        ranked=sorted((r for r in cards if int(r[m+'_n'])>=20 and r['card']!='Zurgo Stormrender'),
                      key=lambda r:-float(r[m+'_wr']))
        last=None
        for i,r in enumerate(ranked,1):
            if r[m+'_wr']!=last: rank,last=i,r[m+'_wr']
            r[m+'_rank']=rank
    for r in cards:
        ranks=[r.get(m+'_rank','') for m in ('drawn','played','t4')]
        r['rank_sum']=sum(ranks) if all(isinstance(x,int) for x in ranks) else ''
    fields=list(dict.fromkeys(k for r in cards for k in r))
    write(folder/'cards.csv',cards,fields)
    targets=read(folder/'targets.csv')
    sources=[dict(bracket='B4',card=r['target'],origin='Tutor',source=r['tutor'],
                  n=r['accessed_n'],wr=r['accessed_wr']) for r in targets if int(r['accessed_n'])]
    write(folder/'sources.csv',sources,['bracket','card','origin','source','n','wr'])
    write(folder/'composition.csv',[],['bracket','metric','count','n','wr'])
    summary=json.loads((folder/'summary.json').read_text())
    summary.update(report_title='Zurgo B4 · Tutorprüfung',description='Sechs Tutoren gegen acht markierte Cuts; 50 T4-Zugriffe je Tutor.',
                   metric_schema='tutor-draw-separate-board-played-v2')
    (folder/'summary.json').write_text(json.dumps(summary,indent=2,ensure_ascii=False)+'\n')
    esc=lambda x:html.escape(str(x))
    extra='<h2>Tutoren</h2><p><a href="tutors.csv">Tutorwerte</a> · <a href="targets.csv">Alle Tutorziele</a> · <a href="cuts.csv">Cuts</a> · <a href="analysis.md">Analyse</a></p>'
    extra+='<h2>Häufigste Ziele je Tutor</h2><p>Such- und Play-Zahlen sind Spiele mit diesem Ziel. WR bedingt auf diese Beobachtung.</p>'
    extra+='<table><thead><tr>'+''.join('<th>'+x+'</th>' for x in ('Tutor','Ziel','Gesucht N','Gesucht WR','Ausgespielt N','Ausgespielt WR'))+'</tr></thead><tbody>'
    seen={}
    for r in targets:
        t=r['tutor'];seen[t]=seen.get(t,0)+1
        if seen[t]>5:continue
        extra+='<tr>'+''.join('<td>'+esc(x)+'</td>' for x in (t,r['target'],r['searched_n'],r['searched_wr']+'%',r['played_n'],r['played_wr']+'%' if r['played_wr'] else '–'))+'</tr>'
    extra+='</tbody></table>'
    if (folder/'comparison.csv').exists():
        extra+='<h2>Vorher / nachher</h2><p><a href="comparison.csv">Tutorvergleich</a> · <a href="target_comparison.csv">Zielvergleich</a></p>'
        extra+='<table><thead><tr>'+''.join('<th>'+x+'</th>' for x in
            ('Tutor','Drawn vorher','Drawn nachher','Played vorher','Played nachher','T4 vorher','T4 nachher'))+'</tr></thead><tbody>'
        for r in read(folder/'comparison.csv'):
            vals=[r['tutor']]
            for m in ('drawn','played','t4'):
                for v in ('old','new'):
                    vals.append(f"{float(r[v+'_'+m+'_wr']):.1f}% ({r[v+'_'+m+'_wins']}/{r[v+'_'+m+'_n']})")
            extra+='<tr>'+''.join('<td>'+esc(x)+'</td>' for x in vals)+'</tr>'
        extra+='</tbody></table>'
    page=render_run(folder,'B4',title=summary['report_title'],description=summary['description'])
    (folder/'report.html').write_text(page.replace('</body>',extra+'</body>'),encoding='utf8')
if __name__=='__main__':main(Path(sys.argv[1]))
