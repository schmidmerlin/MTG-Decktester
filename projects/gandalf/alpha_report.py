"""Complete exploratory card metrics. Only valid completed games enter rates."""
import csv
import json
from math import sqrt
from html import escape

def interval(w,n):
    if not n:return None,None
    p=w/n; z=1.96; d=1+z*z/n
    c=(p+z*z/(2*n))/d
    r=z*sqrt(p*(1-p)/n+z*z/(4*n*n))/d
    return round(100*(c-r),3),round(100*(c+r),3)

def report(out,identity,stats,counts,outcomes,total):
    valid=sum(outcomes[k] for k in ('win','loss','draw'))
    rows=[]
    for n in identity['deck']+['Gandalf, Party Guest']+identity['pool']+identity['land_pool']:
        row={'card':n,'group': 'incoming land' if n in identity['land_pool'] else
            'incoming nonland' if n in identity['pool'] else 'Alpha'}
        for k in ('overall','drawn','played','t4'):
            a,w=stats[n][k]
            lo,hi=interval(w,a)
            row.update({k+'_n':a,k+'_wins':w,k+'_wr':round(100*w/a,3) if a else '',
                        k+'_lo':lo if a else '',k+'_hi':hi if a else ''})
        rows.append(row)
    rows.sort(key=lambda r:(-(r['drawn_wr'] if r['drawn_wr']!='' else -1),r['card']))
    with (out/'cards.csv').open('w',newline='') as f:
        w=csv.DictWriter(f,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)
    summary=dict(bracket=identity['bracket'],games=total,valid=valid,outcomes=outcomes,
        overall_wr=round(100*outcomes['win']/valid,3) if valid else None,
        minimum_incoming_drawn=min(counts[n] for n in identity['pool']+identity['land_pool']),
        incoming_drawn=dict(counts),metrics='Drawn: retained opening, natural draws and fetches; played: cast or land, including fetch to battlefield. T4: drawn through end of own turn 4. Limits excluded, draws included. Tutor access excluded from Drawn.',
        limitations=['Two nonland and one land swap occur together. Card WR is conditional and not causal.',
        'Incoming coverage balanced by observed draws, never by outcomes. Land cuts include modal lands.',
        'Opponent profiles and library searches are abstracted; lands granted by Winds of Abandon are modeled as opponent land count.',
        'Finite turn limit excluded from WR. Wilson intervals do not account for dependence between cards.'])
    (out/'summary.json').write_text(json.dumps(summary,indent=2)+'\n')
    body=[]
    for r in rows:
        cells=[escape(r['card']),escape(r['group'])]
        for k in ('drawn','played','t4'):
            cells.append(f"{r[k+'_wr']:.2f}% ({r[k+'_n']})" if r[k+'_n'] else '—')
        body.append('<tr>'+''.join('<td>'+c+'</td>' for c in cells)+'</tr>')
    page='''<!doctype html><html lang="en"><meta charset="utf-8"><title>Gandalf random swaps</title>
<style>body{font:16px system-ui;margin:24px}table{border-collapse:collapse}td,th{padding:7px;border:1px solid #bbb}th{cursor:pointer;background:#ddd}tr:nth-child(even){background:#f5f5f5}</style>'''
    page+=f"<h1>Gandalf Alpha · {identity['bracket']} · 2+1 random swaps</h1><p>{total} games, {valid} valid, {summary['overall_wr']}% WR. Outcomes: {escape(str(dict(outcomes)))}. Minimum incoming Drawn N={summary['minimum_incoming_drawn']}.</p>"
    page+='<p>All Alpha and incoming cards. Rates with sample sizes. Limits excluded. <a href="cards.csv">CSV with intervals</a> · <a href="summary.json">Summary</a> · <a href="run.json">Configuration</a></p>'
    page+='<table><thead><tr>'+''.join('<th>'+h+'</th>' for h in ['Card','Group','Drawn WR (N)','Played WR (N)','T4 WR (N)'])+'</tr></thead><tbody>'+''.join(body)+'</tbody></table>'
    page+='''<script>document.querySelectorAll("th").forEach((h,i)=>h.onclick=()=>{let b=document.querySelector("tbody"),d=h.dataset.d==="1"?-1:1;h.dataset.d=d;[...b.rows].sort((a,c)=>d*(i<2?a.cells[i].textContent.localeCompare(c.cells[i].textContent):parseFloat(a.cells[i].textContent)-parseFloat(c.cells[i].textContent))).forEach(r=>b.append(r))});</script></html>'''
    (out/'report.html').write_text(page)
