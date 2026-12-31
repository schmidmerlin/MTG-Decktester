"""Render a self-contained, sortable report from saved draw-target random swaps."""
import argparse
import csv
import gzip
import html
import json
from collections import Counter
from pathlib import Path


def render(p):
    spec=json.loads((p/"manifest.json").read_text())
    rows=list(csv.DictReader((p/"cards.csv").open()))
    base=[json.loads(l) for l in gzip.open(p/"baseline.jsonl.gz","rt")]
    summary=json.loads((p/"summary.json").read_text())
    assert len(base)==300
    assert all(int(r["drawn_n"])==300 for r in rows if r["role"]=="candidate")
    for f in p.glob("candidate-*.jsonl.gz"):
        with gzip.open(f,"rt") as stream:
            for line in stream:
                g=json.loads(line)
                assert g["cut"] in spec["eligible"]
                assert g["cut"] not in spec["top20"] and g["cut"] not in spec["lands"]
    fields=["card"]
    for k in ("drawn","played","t4"):
        fields += [k+"_n",k+"_wins",k+"_wr"]
    base_rows=[]
    for n in spec["main"] + ["Gandalf, Party Guest"]:
        row={"card":n}
        for k in ("drawn","played","t4"):
            selected=[g for g in base if n in g[k]]
            wins=sum(g["outcome"]=="win" for g in selected)
            row.update({k+"_n":len(selected),k+"_wins":wins,
                        k+"_wr":100*wins/len(selected) if selected else ""})
        base_rows.append(row)
    with (p/"baseline_cards.csv").open("w",newline="") as f:
        w=csv.DictWriter(f,fieldnames=fields);w.writeheader();w.writerows(base_rows)
    candidates=[r for r in rows if r["role"]=="candidate"]
    ranks={}
    for k in ("drawn","played","t4"):
        ranks[k]= {r["card"]:i+1 for i,r in enumerate(sorted(
            candidates,key=lambda r:(-float(r[k+"_wr"] or 0),r["card"])))}
    def table(records, candidates_only=False):
        body=[]
        for r in records:
            n=r["card"]; cells=[html.escape(n)]
            for k in ("drawn","played","t4"):
                v=r[k+"_wr"]; cells += [f"{float(v):.2f}%" if v != "" else "—",str(r[k+"_n"])]
            if candidates_only:
                cells += [str(sum(ranks[k][n] for k in ranks))]
            body.append("<tr>"+"".join("<td>"+v+"</td>" for v in cells)+"</tr>")
        heads=["Card","WR Drawn","Drawn N","WR Played","Played N","WR T4","T4 N"]
        if candidates_only: heads+=["Rank sum"]
        return '<table><thead><tr>'+''.join('<th tabindex="0">'+h+'</th>' for h in heads)+'</tr></thead><tbody>'+''.join(body)+'</tbody></table>'
    candidates.sort(key=lambda r:-float(r["drawn_wr"]))
    ordered=sorted(rows,key=lambda r: (r["role"]!="candidate",-float(r["drawn_wr"] or 0)))
    outcomes=summary["outcomes"]; bo=Counter(g["outcome"] for g in base)
    page='''<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>Gandalf B3 random swaps</title><style>
body{font:16px system-ui,sans-serif;max-width:1150px;margin:2rem auto;padding:0 1rem;color:#172437;background:#f7f9fc}
h1,h2{color:#233b64} table{border-collapse:collapse;width:100%;background:white;font-variant-numeric:tabular-nums}
td,th{padding:.48rem;text-align:right;border-bottom:1px solid #dce2eb}td:first-child,th:first-child{text-align:left}
th{background:#233b64;color:white;cursor:pointer;position:sticky;top:0}tr:nth-child(even){background:#eef3fa}
input{padding:.5rem;width:min(90%,25rem)}.scroll{overflow:auto}a{color:#2458a0}p{line-height:1.5}
</style><h1>Gandalf B3 · Random swaps</h1>'''
    page+=f'<p>12 candidates, 300 draws each. {sum(outcomes.values()):,} swap games. {outcomes["win"]:,} wins, {outcomes["loss"]:,} losses, {outcomes.get("limit",0)} limits, {outcomes.get("draw",0)} draws. Independent baseline: {bo["win"]}/300 wins ({bo["win"]/3:.2f}%).</p>'
    page+='<p>One random legal cut per game. Lands, modal lands, top 20 by historical WR Drawn and previously protected interaction are frozen. Drawn includes natural and fetch access, excluding tutors and bounce. WR uses wins divided by observed games, including turn limits as non-wins. T4 means access by end of turn 4. Conditional WR is not a causal swap effect. Baseline is separate.</p>'
    page+='<p>Sources <a href="cards.csv">All cards CSV</a> · <a href="baseline_cards.csv">Baseline CSV</a> · <a href="manifest.json">Design</a> · <a href="summary.json">Outcomes and cuts</a></p>'
    page+='<h2>Candidate ranking</h2><div class="scroll">'+table(candidates,True)+'</div>'
    page+='<h2>All cards across swap games</h2><p>Each reference card is counted only in games where it was in the deck. Click headers to sort.</p><input id="filter" placeholder="Filter cards"><div class="scroll">'+table(ordered)+'</div>'
    page+='<h2>Independent baseline</h2><div class="scroll">'+table(sorted(base_rows,key=lambda r:-float(r["drawn_wr"] or 0)))+'</div>'
    page+='''<script>
document.querySelectorAll("th").forEach(th=>th.onclick=()=>{let t=th.closest("table"),b=t.tBodies[0],i=th.cellIndex,dir=th.dataset.dir==="1"?-1:1;th.dataset.dir=dir;[...b.rows].sort((a,c)=>{let x=a.cells[i].textContent,y=c.cells[i].textContent;return dir*(i&&x!=="—"&&y!=="—"?parseFloat(x)-parseFloat(y):x.localeCompare(y))}).forEach(r=>b.appendChild(r))});
document.getElementById("filter").oninput=e=>{let t=document.querySelectorAll("table")[1];[...t.tBodies[0].rows].forEach(r=>r.hidden=!r.cells[0].textContent.toLowerCase().includes(e.target.value.toLowerCase()))};
</script></html>'''
    (p/"report.html").write_text(page)


if __name__=="__main__":
    a=argparse.ArgumentParser();a.add_argument("path",type=Path);render(a.parse_args().path)
