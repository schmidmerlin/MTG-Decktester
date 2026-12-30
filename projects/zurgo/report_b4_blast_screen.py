"""Build the sortable report for the paired B4 candidate screen."""
import argparse
import csv
import html
import json
from pathlib import Path
from .run_b4_blast_screen import CANDIDATES, CUT
from .review_adapter import submitted
from .sideboard_preflight import load_pool

def main():
    p=argparse.ArgumentParser()
    p.add_argument('source',type=Path)
    a=p.parse_args()
    s=json.loads((a.source/'summary.json').read_text())
    data,_=submitted()
    data.update(load_pool()[3])
    metrics=s['metrics']
    ranks={}
    for key in ('drawn','played','t4'):
        values=sorted((m[key]['wins']/m[key]['n'] for c,m in metrics.items()
                       if m[key].get('n',0)>=20),reverse=True)
        ranks[key]={v:1+values.index(v) for v in values}
    rows=[]
    for c,m in metrics.items():
        row={'card':c,'type':data.get(c,{}).get('type_line','').split(' // ')[0]}
        rr=[]
        for key in ('drawn','played','t4'):
            n=m[key].get('n',0); w=m[key].get('wins',0)
            row[key+'_n']=n;row[key+'_wins']=w
            row[key+'_wr']=100*w/n if n else None
            rr.append(ranks[key].get(w/n) if n>=20 else None)
        row['rank_sum']=sum(rr) if all(x is not None for x in rr) else None
        rows.append(row)
    rows.sort(key=lambda r:(r['rank_sum'] is None,r['rank_sum'] or 999,r['card']))
    with (a.source/'cards.csv').open('w',newline='') as f:
        w=csv.DictWriter(f,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)
    esc=html.escape
    def pct(m,k):
        n=m[k].get('n',0)
        return f"{100*m[k].get('wins',0)/n:.1f}% ({m[k].get('wins',0)}/{n})" if n else '–'
    comparisons=[]
    for c in CANDIDATES:
        x=s['comparisons'][c];lo,hi=x['ci95_pp']
        comparisons.append('<tr>'+''.join('<td>'+esc(str(v))+'</td>' for v in
          [c,x['n'],f"{x['wins']}/{x['n']}",f"{x['reference_wins']}/{x['n']}",
           f"{x['delta_pp']:+.2f}",f"{lo:+.2f} bis {hi:+.2f}",
           pct(metrics[c],'drawn'),pct(metrics[c],'played'),pct(metrics[c],'t4')])+'</tr>')
    full=[]
    for r in rows:
        c=r['card'];m=metrics[c]
        full.append('<tr'+(' class="candidate"' if c in CANDIDATES else '')+'>'+
          ''.join('<td>'+esc(str(v))+'</td>' for v in
          [c,r['type'],pct(m,'drawn'),pct(m,'played'),pct(m,'t4'),
           r['rank_sum'] if r['rank_sum'] is not None else '–'])+'</tr>')
    doc='''<!doctype html><html lang="de"><meta charset="utf-8">
<title>Zurgo B4 · Blast screen</title><style>
body{font:15px system-ui;margin:2rem;color:#192838}table{border-collapse:collapse;width:100%;margin:1rem 0}
td,th{padding:.45rem;border-bottom:1px solid #ccd5dd;text-align:left}th{background:#18364d;color:white;cursor:pointer}
tr:nth-child(even){background:#f1f5f8}.candidate{background:#d5e8fa!important}input{padding:.5rem;width:22rem;max-width:95%}
</style><h1>Zurgo B4 · Einzelkartenvergleich</h1>
<p>36-Länder-Referenz, je 300 Versuche pro Variante. Jede Karte ersetzt Dolmen Gate.
Identische Seeds und Sitzrotation. Limits werden paarweise ausgeschlossen.
Die Intervalle sind unbereinigt und beschreiben gepaarte Siegunterschiede.</p>
<h2>Vergleich mit der Referenz</h2><table><thead><tr><th>Karte</th><th>N Paare</th><th>Siege</th><th>Referenz</th><th>Δ pp</th><th>95%-Intervall pp</th><th>Drawn</th><th>Played</th><th>T4</th></tr></thead><tbody>'''+''.join(comparisons)+'''</tbody></table>
<p>Die beiden Blasts wurden jeweils nur einmal gespielt. Die identischen Ergebnisse erlauben keine Aussage über ihre Gleichwertigkeit unter realen Gegnern.</p>
<h2>Alle Karten</h2><p>Alle gültigen Partien der jeweiligen Startlisten, einschliesslich Varianten, zusammengefasst. Commander ohne Drawn/T4. Rangsumme nur bei mindestens 20 Beobachtungen je Index. Spalten anklicken zum Sortieren.</p>
<input id="filter" placeholder="Karte suchen"><table id="all"><thead><tr><th>Karte</th><th>Typ</th><th>Drawn</th><th>Played</th><th>T4</th><th>Rangsumme</th></tr></thead><tbody>'''+''.join(full)+'''</tbody></table>
<script>
const table=document.querySelector('#all'),body=table.tBodies[0];let dir=1,last=-1;
table.querySelectorAll('th').forEach((h,i)=>h.onclick=()=>{dir=last===i?-dir:1;last=i;
const val=r=>r.cells[i].textContent;const num=s=>s==='–'?-Infinity:parseFloat(s);
[...body.rows].sort((a,b)=>dir*(i>=2?num(val(a))-num(val(b)):val(a).localeCompare(val(b)))).forEach(r=>body.append(r));});
document.querySelector('#filter').oninput=e=>[...body.rows].forEach(r=>r.hidden=!r.cells[0].textContent.toLowerCase().includes(e.target.value.toLowerCase()));
</script></html>'''
    (a.source/'report.html').write_text(doc,encoding='utf8')
if __name__=='__main__':main()
