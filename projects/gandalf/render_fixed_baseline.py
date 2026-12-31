"""Render standard report tables from the completed fixed baseline."""
import csv
import html
import json
from pathlib import Path
from .pool_review import data


def render(p):
    p=Path(p)
    s=json.loads((p/'summary.json').read_text())
    rows=list(csv.DictReader((p/'cards.csv').open()))
    # This renderer is intended for the original baseline output.
    valid=s['valid']; wins=s['outcomes']['win']
    from math import sqrt
    z=1.959963984540054
    def interval(n,w):
        if not n:return '', '', ''
        q=w/n; d=1+z*z/n; c=(q+z*z/(2*n))/d
        h=z*sqrt(q*(1-q)/n+z*z/(4*n*n))/d
        return 100*q,max(0,100*(c-h)),min(100,100*(c+h))
    cards=data()
    extra=json.loads((Path(__file__).parent/'throughput_oracle.json').read_text())
    cards.update(extra)
    for r in rows:
        n=r['card']; r.update(bracket='B3',origin='Commander' if n=='Gandalf, Party Guest' else 'Main',
            category=cards[n]['type_line'],overall_n=valid,overall_wins=wins,
            tutored_n=0,tutored_wins=0,tutored_wr='',tutored_lo='',tutored_hi='')
        r['overall_wr'],r['overall_lo'],r['overall_hi']=interval(valid,wins)
    for k in ('drawn','played','t4'):
        vals=sorted((float(r[k+'_wr']) for r in rows if int(r[k+'_n'])>=20),reverse=True)
        ranks={}
        for i,v in enumerate(vals,1):ranks.setdefault(v,i)
        for r in rows:r[k+'_rank']=ranks[float(r[k+'_wr'])] if int(r[k+'_n'])>=20 else ''
    for r in rows:
        ranks=[r[k+'_rank'] for k in ('drawn','played','t4')]
        r['rank_sum']=sum(ranks) if all(ranks) else ''
    with (p/'cards.csv').open('w',newline='') as f:
        w=csv.DictWriter(f,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)
    s['technical_limits']=s['outcomes'].get('limit',0)
    s['tutor_note']='Tutor access was not collected separately.'
    (p/'summary.json').write_text(json.dumps(s,indent=2)+'\n')
    (p/'selection.json').write_text(json.dumps(dict(bracket='B3',swaps=s['swaps'],main=s['main']),indent=2)+'\n')
    (p/'sources.csv').write_text('source,status\ntutor,not collected\n')
    (p/'composition.csv').write_text('zone,count\nCommander,1\nMain,99\n')
    esc=lambda x:html.escape(str(x))
    body=[]
    for r in rows:
        cells=[esc(r['card']),r['origin']]
        for k in ('drawn','played','t4'):
            v=r[k+'_wr'];cells.extend([f'{float(v):.2f}%' if v!='' else '—',r[k+'_n']])
        cells.append(r['rank_sum'] or '—')
        body.append('<tr>'+''.join('<td>'+str(c)+'</td>' for c in cells)+'</tr>')
    headers=['Card','Origin','Drawn WR','Drawn N','Played WR','Played N','T4 WR','T4 N','Rank sum']
    page='''<!doctype html><html lang="en"><meta charset="utf-8"><title>Gandalf B3 N1000</title>
<style>html{-webkit-text-size-adjust:none;text-size-adjust:none}body{font:16px system-ui;margin:24px}table{border-collapse:collapse}th,td{padding:7px 12px;border:1px solid #ddd;white-space:nowrap}th{cursor:pointer;background:#ddd}tr:nth-child(even){background:#f5f5f5}</style>
<h1>Gandalf B3 · N1000 fixed baseline</h1>'''
    page+=f'<p>1,000 games · {wins} wins · {s["outcomes"].get("loss",0)} losses · {s["technical_limits"]} limits. Valid WR {s["win_ratio"]:.2f}%.</p>'
    page+='<p>Fixed deck, no in-game swaps. Limits excluded. Drawn includes opening, natural and fetch access. T4 uses own turns. Tutor access not separately recorded. Conditional WRs are descriptive.</p><p><a href="cards.csv">All cards and Wilson intervals</a> · <a href="summary.json">Summary</a> · <a href="run.json">Run configuration</a></p><table><thead><tr>'
    page+=''.join('<th>'+h+'</th>' for h in headers)+'</tr></thead><tbody>'+''.join(body)+'</tbody></table>'
    page+='''<script>document.querySelectorAll('th').forEach((h,i)=>h.onclick=()=>{let b=document.querySelector('tbody'),d=h.dataset.d==='1'?-1:1;h.dataset.d=d;[...b.rows].sort((a,c)=>{let x=a.cells[i].textContent,y=c.cells[i].textContent;return d*(i<2?x.localeCompare(y):(x==='—'?Infinity:parseFloat(x))-(y==='—'?Infinity:parseFloat(y)))}).forEach(r=>b.append(r))});</script></html>'''
    (p/'report.html').write_text(page)


if __name__=='__main__':
    import sys
    render(sys.argv[1])
