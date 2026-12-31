"""Render the fixed N1000 baseline and its protected bottom-ten shortlist."""
import csv
import html
import json
from collections import Counter
from .audit import HERE
from .alpha_pilot import AlphaPilot
from .rules import spell_type
from .report_sequential_v3 import ci

def main():
    src=HERE/"results/confirmed-v3-b3-n1000";dst=src/"public";dst.mkdir(exist_ok=True)
    m=json.loads((src/"manifest.json").read_text())
    raw=list(csv.DictReader((src/"baseline-cards.csv").open()))
    data=AlphaPilot().data; roles={r["card"]:r["primary_role"] for r in csv.DictReader((HERE/"roles.csv").open())}
    valid=m["metrics"]["valid"];wins=m["metrics"]["outcomes"]["win"]
    rows=[]
    for r in raw:
        n=r["card"]; typ=spell_type(data.get(n,{})).split()
        cat=("Commander" if n=="Gandalf, Party Guest" else "Land" if "Land" in typ else
             "Interaction" if n in m["protected"] and roles.get(n)=="Interaktion" else
             "Ramp" if roles.get(n)=="Mana/Ramp" else "Creature" if "Creature" in typ else "Utility")
        row=dict(card=n,bracket="B3",origin="Main",category=cat)
        for k in ("overall","drawn","played","t4"):
            count,won=(valid,wins) if k=="overall" else (int(r[k+"_n"]),int(r[k+"_wins"]))
            wr,lo,hi=ci(won,count)
            row.update({k+"_n":count,k+"_wins":won,k+"_wr":wr,k+"_lo":lo,k+"_hi":hi})
        for k in ("n","wins","wr","lo","hi"):row["tutored_"+k]=""
        rows.append(row)
    for k in ("drawn","played","t4"):
        for r in rows:
            r[k+"_rank"]=1+sum(q[k+"_n"]>0 and q[k+"_wr"]>r[k+"_wr"] for q in rows) if r[k+"_n"] and r["card"]!="Gandalf, Party Guest" else ""
    for r in rows:
        ranks=[r[k+"_rank"] for k in ("drawn","played","t4")]
        r["rank_sum"]=sum(ranks) if all(ranks) else ""
    rows.sort(key=lambda r:(r["origin"],-(r["drawn_wr"] if r["drawn_n"] else -1),r["card"]))
    with (dst/"cards.csv").open("w",newline="") as f:
        w=csv.DictWriter(f,fieldnames=list(rows[0]),lineterminator="\n");w.writeheader();w.writerows(rows)
    summary=dict(bracket="B3",attempts=m["attempts"],outcomes=m["metrics"]["outcomes"],technical_limits=m["metrics"]["outcomes"].get("limit",0),
                 valid=valid,wr=m["metrics"]["wr"],unmeasured_metrics=["tutored"],bottom10=m["bottom10"],swap_tests_started=False)
    for filename,value in [("summary.json",summary),("selection.json",{k:m[k] for k in ("bottom10","protected","ranking_rule","seed")})]:
        (dst/filename).write_text(json.dumps(value,indent=2)+"\n")
    with (dst/"sources.csv").open("w",newline="") as f:
        w=csv.writer(f,lineterminator="\n");w.writerow(["card","source","drawn_n"])
        for r in rows:w.writerow([r["card"],"natural_or_fetch",r["drawn_n"]])
    types=[spell_type(data[n]).split() for n in m["deck"]]
    comp=[("lands",sum("Land" in t for t in types)),("creatures",sum("Creature" in t for t in types)),
          ("ramp",sum(roles.get(n)=="Mana/Ramp" or n=="Sol Ring" for n in m["deck"]))]
    with (dst/"composition.csv").open("w",newline="") as f:
        w=csv.writer(f,lineterminator="\n");w.writerow(["category","count","n","wins","wr"])
        for k,v in comp:w.writerow([k,v,valid,wins,100*wins/valid])
    def cells(r):
        v=[html.escape(r["card"]),r["category"]]
        for k in ("drawn","played","t4"):
            v.extend([f'{r[k+"_wr"]:.2f}%' if r[k+"_n"] else "—",str(r[k+"_n"])])
        return "<tr>"+"".join("<td>"+c+"</td>" for c in v+[str(r["rank_sum"] or "—")])+"</tr>"
    by={r["card"]:r for r in rows}
    cuts="".join(cells(by[n]) for n in m["bottom10"])
    page="""<!doctype html><html lang="en"><meta charset="utf-8"><title>Gandalf confirmed v3 B3</title>
<style>body{font:16px system-ui;margin:24px;max-width:1200px}td,th{padding:7px;border:1px solid #ddd;text-align:left}table{border-collapse:collapse}th{background:#ddd;cursor:pointer}tr:nth-child(even){background:#f5f5f5}</style>
<h1>Gandalf · Confirmed v3 · B3 N1000</h1>"""+f"<p>{wins} wins, {m['metrics']['outcomes'].get('loss',0)} losses, {summary['technical_limits']} limits. Valid WR {summary['wr']:.2f}%.</p>"+"""
<p>Fixed main, no swap games. Bottom ten exclude lands, modal lands, interaction, Arcane Signet and previously protected cards, with recorded cut exceptions. Ranked by Drawn WR, minimum N=100. Newly approved cards are not automatically cut.</p>
<p><a href="cards.csv">Full metrics</a> · <a href="summary.json">Summary</a> · <a href="selection.json">Selection</a></p>
<h2>Eligible bottom ten</h2>"""+table(cuts)+"""<h2>All cards</h2>"""+table("".join(map(cells,rows)))+"""
<script>document.querySelectorAll('table').forEach(t=>t.querySelectorAll('th').forEach((h,i)=>h.onclick=()=>{let b=t.tBodies[0],d=h.dataset.d==='1'?-1:1;h.dataset.d=d;[...b.rows].sort((a,c)=>d*a.cells[i].textContent.localeCompare(c.cells[i].textContent,undefined,{numeric:true})).forEach(r=>b.append(r))}))</script></html>"""
    (dst/"report.html").write_text(page)
def table(body):
    return "<table><thead><tr>"+"".join("<th>"+x+"</th>" for x in ("Card","Category","Drawn WR","Drawn N","Played WR","Played N","T4 WR","T4 N","Rank sum"))+"</tr></thead><tbody>"+body+"</tbody></table>"
if __name__=="__main__":main()
