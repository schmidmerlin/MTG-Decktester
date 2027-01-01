"""Build the combined report from completed Sol Ring land tests."""
import csv
import html
import json
import shutil
from .audit import HERE

def main():
    p=HERE/'results/v4-b4-sol-ring-land-n1000'
    labels=['baseline','triome','three-tree']
    rows={}
    for label in labels:
        with (p/label/'cards.csv').open() as f:
            rows[label]={r['card']:r for r in csv.DictReader(f)}
    names=sorted(set().union(*(set(r) for r in rows.values())))
    fields=[k+'_'+v for k in ('drawn','played','t4') for v in ('n','wr')]
    with (p/'cards-comparison.csv').open('w',newline='') as f:
        w=csv.writer(f)
        w.writerow(['card']+[label+'_'+k for label in labels for k in fields])
        for c in names:
            w.writerow([c]+[rows[label].get(c,{}).get(k,'') for label in labels for k in fields])
    s=json.loads((p/'comparison.json').read_text())
    table=[]
    for c in names:
        cells=[html.escape(c)]
        for label in labels:
            r=rows[label].get(c,{})
            for k in ('drawn','played','t4'):
                v=r.get(k+'_wr','')
                cells.append(f'{float(v):.2f}% ({r[k+"_n"]})' if v else '—')
        table.append('<tr>'+''.join('<td>'+v+'</td>' for v in cells)+'</tr>')
    heads=['Card']+[label+' '+k for label in labels for k in ('Drawn','Played','T4')]
    page='''<!doctype html><html lang="en"><meta charset="utf-8"><title>Gandalf B4 N1000 Sol Ring</title>
<style>body{font:15px system-ui;margin:24px}table{border-collapse:collapse}td,th{padding:6px 10px;border:1px solid #ccc;white-space:nowrap}th{background:#eee;cursor:pointer}tr:nth-child(even){background:#fafafa}.scroll{overflow:auto}</style>
<h1>Gandalf B4 N1000 · Sol Ring land swaps</h1>
<p>1,000 attempts per arm. First 300 seeds reused, 2,100 new games.</p>
<p><a href="analysis.md">Analysis</a> · <a href="comparison.json">Paired results</a> · <a href="cards-comparison.csv">All card metrics</a> · <a href="run.json">Run manifest</a></p>
<table><tr><th>Arm</th><th>Wins</th><th>Losses</th><th>Limits</th><th>WR</th></tr>'''
    for label in labels:
        summary=json.loads((p/label/'summary.json').read_text())
        o=summary['outcomes']
        page+='<tr>'+''.join('<td>'+str(x)+'</td>' for x in
            (label,o.get('win',0),o.get('loss',0),o.get('limit',0),f'{summary["win_ratio"]:.2f}%'))+'</tr>'
    page+='</table><h2>Matched comparisons</h2><ul>'
    for label,v in s['comparisons'].items():
        page+=f'<li>{label}: {v["delta_pp"]:+.2f} pp, 95% interval {v["lo_pp"]:+.2f} to {v["hi_pp"]:+.2f} pp ({v["n"]} pairs)</li>'
    page+='</ul><h2>All cards</h2><p>Conditional win rates with sample sizes. Limits excluded.</p><div class="scroll"><table><thead><tr>'
    page+=''.join('<th>'+h+'</th>' for h in heads)+'</tr></thead><tbody>'+''.join(table)+'</tbody></table></div>'
    page+='''<script>document.querySelectorAll('th').forEach((h,i)=>h.onclick=()=>{let b=h.closest('table').tBodies[0],d=h.dataset.d==='1'?-1:1;h.dataset.d=d;[...b.rows].sort((a,c)=>d*(i?a.cells[i].textContent.localeCompare(c.cells[i].textContent,undefined,{numeric:true}):a.cells[i].textContent.localeCompare(c.cells[i].textContent))).forEach(r=>b.append(r))});</script></html>'''
    (p/'comparison.html').write_text(page)
    for name in ('cards.csv','summary.json','sources.csv','selection.json','composition.csv'):
        shutil.copy2(p/'baseline'/name,p/name)
    standard=(p/'baseline'/'report.html').read_text()
    standard=standard.replace('<p><a href="cards.csv">','<p><a href="comparison.html">Combined comparison</a> · <a href="cards.csv">')
    (p/'report.html').write_text(standard)
    (p/'analysis.md').write_text("""# Sol Ring land swaps · B4 N1000

The first 300 games per arm were retained. Another 700 per arm were run,
for 2,100 new games and 3,000 total attempts. Seeds and seats match.

| Arm | Wins | Losses | Limits | Valid WR |
|---|---:|---:|---:|---:|
| V4 baseline | 155 | 840 | 5 | 15.58% |
| Sol Ring for Raugrin Triome | 151 | 845 | 4 | 15.16% |
| Sol Ring for Three Tree City | 152 | 844 | 4 | 15.26% |

Paired differences on 994 jointly valid games per comparison are −0.50 pp
(95% interval −2.17 to +1.16) for Triome and −0.40 pp (−1.33 to +0.52)
for Three Tree City. Neither establishes an improvement.

Sol Ring Drawn WR was 27.65% (N217) in the Triome arm and 32.55% (N212)
in the Three Tree City arm. These conditional statistics do not measure
the impact of the swap. Both variants have one fewer land. Keep the
locked V4 unless a further change is approved.
""")

if __name__=='__main__':
    main()
