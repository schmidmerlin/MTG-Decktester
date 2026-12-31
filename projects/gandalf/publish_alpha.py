"""Convert an Alpha run into the standard publishable report format."""
import csv
import gzip
import json
from collections import Counter
from html import escape
from pathlib import Path
from .alpha_pilot import AlphaPilot
from .strategy import RAMP
from math import sqrt


def publish(folder):
    folder=Path(folder)
    ident=json.loads((folder/'run.json').read_text())
    summary=json.loads((folder/'summary.json').read_text())
    with (folder/'cards.csv').open() as f: rows=list(csv.DictReader(f))
    pilot=AlphaPilot()
    for r in rows:
        r['bracket']=ident['bracket']
        n=r['card']
        r['origin']='Commander' if n=='Gandalf, Party Guest' else r.pop('group')
        r.pop('group',None)
        r['category']=pilot.data.get(n,{}).get('type_line','Unknown')
        for metric in ('overall','drawn','played','t4'):
            a,w=int(r[metric+'_n']),int(r[metric+'_wins'])
            if a:
                p=w/a; z=1.96; d=1+z*z/a
                c=(p+z*z/(2*a))/d
                rad=z*sqrt(p*(1-p)/a+z*z/(4*a*a))/d
                r.update({metric+'_wr':100*p,metric+'_lo':max(0,100*(c-rad)),metric+'_hi':min(100,100*(c+rad))})
        for k in ('n','wins'):r['tutored_'+k]=0
        for k in ('wr','lo','hi'):r['tutored_'+k]=''
    for metric in ('drawn','played','t4'):
        ordered=sorted({float(r[metric+'_wr']) for r in rows if r[metric+'_wr']!=''},reverse=True)
        ranks={v:1+sum(r[metric+'_wr']!='' and float(r[metric+'_wr'])>v for r in rows) for v in ordered}
        for r in rows:r[metric+'_rank']=ranks.get(float(r[metric+'_wr'])) if r[metric+'_wr']!='' else ''
    for r in rows:
        ranks=[r[k+'_rank'] for k in ('drawn','played','t4')]
        r['rank_sum']=sum(ranks) if all(ranks) else ''
    with (folder/'cards.csv').open('w',newline='') as f:
        w=csv.DictWriter(f,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)
    summary['technical_limits']=summary['outcomes'].get('limit',0)
    summary['win_ratio']=summary['overall_wr']
    summary['limitations'].append('Tutor access was not collected in this run; tutor columns are unmeasured.')
    (folder/'summary.json').write_text(json.dumps(summary,indent=2)+'\n')
    (folder/'selection.json').write_text(json.dumps({k:ident[k] for k in ('bracket','deck','pool','land_pool','nonland_cuts','land_cuts','swaps','target_drawn')},indent=2)+'\n')
    (folder/'sources.csv').write_text('source,status\ntutor,not collected\n')
    composition=Counter()
    with gzip.open(folder/'games.jsonl.gz','rt') as f:
        for line in f:
            g=json.loads(line)
            deck=(set(ident['deck'])-set(g['removed']))|set(g['added'])
            lands=sum(pilot.is_land_option(n) for n in deck)
            ramps=sum(n in RAMP for n in deck)
            creatures=sum('Creature' in pilot.data[n]['type_line'].split() for n in deck)
            for category,value in [('lands',lands),('ramp',ramps),('creatures',creatures)]:
                composition[category,value]+=1
    with (folder/'composition.csv').open('w',newline='') as f:
        w=csv.writer(f);w.writerow(['category','count','games']);w.writerows((k,v,n) for (k,v),n in sorted(composition.items()))
    heads=['Card','Origin','Drawn N','Drawn WR','Played N','Played WR','T4 N','T4 WR','Rank sum']
    body=[]
    for r in sorted(rows,key=lambda r:(int(r['rank_sum']) if r['rank_sum'] else 999,r['card'])):
        cells=[r['card'],r['origin']]
        for k in ('drawn','played','t4'):
            cells += [r[k+'_n'],str(r[k+'_wr'])+'%' if r[k+'_wr']!='' else '—']
        cells.append(r['rank_sum'] or '—')
        body.append('<tr>'+''.join('<td>'+escape(str(c))+'</td>' for c in cells)+'</tr>')
    page='<!doctype html><html lang="en"><meta charset="utf-8"><title>Gandalf Alpha random swaps</title><style>body{font:16px system-ui;margin:24px}table{border-collapse:collapse}td,th{padding:7px;border:1px solid #bbb}th{cursor:pointer;background:#ddd}tr:nth-child(even){background:#f5f5f5}</style>'
    page+=f"<h1>Gandalf Alpha · {ident['bracket']} · 2+1</h1><p>{summary['games']} games, {summary['valid']} valid, WR {summary['win_ratio']}%. Outcomes {escape(str(summary['outcomes']))}. Minimum incoming Drawn N {summary['minimum_incoming_drawn']}.</p>"
    page+='<p>All cards. Drawn includes opening, natural and fetch access. Played includes fetch-to-battlefield. T4 is through own turn four. Limits excluded. Tutor access unmeasured. Conditional rates are not causal effects.</p>'
    page+='<p><a href="cards.csv">CSV</a> · <a href="summary.json">Summary</a> · <a href="run.json">Run</a> · <a href="selection.json">Selection</a> · <a href="composition.csv">Composition</a> · <a href="sources.csv">Sources</a></p><table><thead><tr>'+''.join('<th>'+h+'</th>' for h in heads)+'</tr></thead><tbody>'+''.join(body)+'</tbody></table>'
    page+='''<script>document.querySelectorAll("th").forEach((h,i)=>h.onclick=()=>{let b=document.querySelector("tbody"),d=h.dataset.d==="1"?-1:1;h.dataset.d=d;[...b.rows].sort((a,c)=>d*(i<2?a.cells[i].textContent.localeCompare(c.cells[i].textContent):parseFloat(a.cells[i].textContent)-parseFloat(c.cells[i].textContent))).forEach(r=>b.append(r))});</script></html>'''
    (folder/'report.html').write_text(page)

if __name__=='__main__':
    import sys
    publish(sys.argv[1])
