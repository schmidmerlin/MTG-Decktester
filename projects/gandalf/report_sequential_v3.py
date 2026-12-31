"""Publish a complete card report for the sequential B3 screen."""
import csv
import gzip
import html
import json
import math
from collections import Counter
from pathlib import Path
from .audit import HERE
from .run_sequential_v3 import PAIRS
from .alpha_pilot import AlphaPilot
from .rules import spell_type

def ci(w,n):
    if not n:return "","",""
    p=w/n;z=1.95996398454;d=1+z*z/n
    c=(p+z*z/(2*n))/d
    h=z*math.sqrt(p*(1-p)/n+z*z/(4*n*n))/d
    return 100*p,100*(c-h),100*(c+h)

def main():
    src=HERE/"results/sequential-v3-b3-n300"
    dst=src/"public";dst.mkdir(exist_ok=True)
    m=json.loads((src/"manifest.json").read_text())
    labels=["baseline"]+[f"step-{i:02d}" for i in range(1,6)]
    validation=["validation-base","validation-candidate"] if isinstance(m.get("validation"),dict) else []
    decks={"baseline":m["reference"]};current=m["reference"][:]
    for i,s in enumerate(m["steps"],1):
        trial=[s["incoming"] if n==s["outgoing"] else n for n in current]
        decks[f"step-{i:02d}"]=trial
        if s["accepted"]:current=trial
    if validation:
        v=m["validation"];decks[validation[0]]=m["reference"]
        decks[validation[1]]=[v["incoming"] if n==v["outgoing"] else n for n in current]
    data=AlphaPilot().data
    allstats={};armrows=[];outcomes=Counter();composition=Counter()
    for label in labels+validation:
        deck=decks[label]+["Gandalf, Party Guest"]
        with gzip.open(src/(label+".jsonl.gz"),"rt") as f: games=[json.loads(l) for l in f]
        valid=[g for g in games if g["outcome"] in ("win","loss","draw")]
        if label in labels:
            outcomes.update(g["outcome"] for g in games)
            types=[spell_type(data[n]).split() for n in decks[label]]
            for k,v in [("lands",sum("Land" in t for t in types)),("creatures",sum("Creature" in t for t in types)),
                        ("ramp",sum(n in {"Sol Ring","Arcane Signet","Talisman of Creativity","Talisman of Progress","Relic of Legends","Fellwar Stone","Jeska's Will"} for n in decks[label]))]:
                composition[(k,v,"n")]+=len(valid)
                composition[(k,v,"wins")]+=sum(g["outcome"]=="win" for g in valid)
        for card in deck:
            count={"overall":[len(valid),sum(g["outcome"]=="win" for g in valid)]}
            for k in ("drawn","played","t4"):
                selected=[g for g in valid if card in g[k]]
                count[k]=[len(selected),sum(g["outcome"]=="win" for g in selected)]
            row={"arm":label,"card":card}
            for k,(n,w) in count.items():
                row.update({k+"_n":n,k+"_wins":w,k+"_wr":100*w/n if n else ""})
            armrows.append(row)
            if label not in labels:continue
            a=allstats.setdefault(card,{k:[0,0] for k in count})
            for k,(n,w) in count.items():a[k][0]+=n;a[k][1]+=w
    with (dst/"arms.csv").open("w",newline="") as f:
        w=csv.DictWriter(f,fieldnames=list(armrows[0]));w.writeheader();w.writerows(armrows)
    rows=[]
    for card,a in allstats.items():
        row=dict(card=card,bracket="B3",origin="Main" if card in m["reference"] or card=="Gandalf, Party Guest" else "Candidate",category="Utility")
        typ=spell_type(data.get(card,{})).split()
        row["category"]=("Commander" if card=="Gandalf, Party Guest" else "Land" if "Land" in typ else
                         "Creature" if "Creature" in typ else "Interaction" if card in {"Arcane Denial","Swan Song","Path to Exile","An Offer You Can't Refuse"} else "Utility")
        for k,(n,w) in a.items():
            wr,lo,hi=ci(w,n)
            row.update({k+"_n":n,k+"_wins":w,k+"_wr":wr,k+"_lo":lo,k+"_hi":hi})
        for x in ("n","wins","wr","lo","hi"):row["tutored_"+x]=""
        rows.append(row)
    for k in ("drawn","played","t4"):
        for r in rows:
            r[k+"_rank"]=1+sum(q[k+"_n"]>0 and q[k+"_wr"]>r[k+"_wr"] for q in rows) if r[k+"_n"] else ""
    for r in rows:
        ranks=[r[k+"_rank"] for k in ("drawn","played","t4")]
        r["rank_sum"]=sum(ranks) if all(ranks) else ""
    rows.sort(key=lambda r:(r["origin"]!="Main",-(r["drawn_wr"] or 0),r["card"]))
    with (dst/"cards.csv").open("w",newline="") as f:
        w=csv.DictWriter(f,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)
    summary={k:m[k] for k in ("bracket","n","budget","games","steps","validation","status")}
    summary.update(outcomes=dict(outcomes),technical_limits=outcomes["limit"],unmeasured_metrics=["tutored"])
    (dst/"summary.json").write_text(json.dumps(summary,indent=2)+"\n")
    (dst/"selection.json").write_text(json.dumps(dict(pairs=PAIRS,screen_seed=m["seed"],validation_seed=m["validation_seed"]),indent=2)+"\n")
    with (dst/"sources.csv").open("w",newline="") as f:
        w=csv.writer(f);w.writerow(["card","source","drawn_n"])
        for r in rows:w.writerow([r["card"],"natural_or_fetch",r["drawn_n"]])
    with (dst/"composition.csv").open("w",newline="") as f:
        w=csv.writer(f);w.writerow(["category","count","n","wins","wr"])
        for k,n in sorted({(k,n) for k,n,_ in composition}):
            a=composition[k,n,"n"];b=composition[k,n,"wins"];w.writerow([k,n,a,b,100*b/a])
    steps=[]
    for s in m["steps"]:
        c=s["comparison"]
        steps.append("<tr>"+"".join("<td>"+html.escape(str(x))+"</td>" for x in
           (s["incoming"],s["outgoing"],f'{c["delta_pp"]:+.2f}',f'{c["lo_pp"]:+.2f} to {c["hi_pp"]:+.2f}',c["n"],"Provisional" if s["accepted"] else "Inconclusive / retained"))+"</tr>")
    body=[]
    for r in rows:
        cells=[html.escape(r["card"]),r["origin"]]
        for k in ("drawn","played","t4"):
            cells.extend([f'{r[k+"_wr"]:.2f}%' if r[k+"_n"] else "—",str(r[k+"_n"])])
        cells.append(str(r["rank_sum"] or "—"))
        body.append("<tr>"+"".join("<td>"+v+"</td>" for v in cells)+"</tr>")
    v=m["validation"];c=v["comparison"]
    page="""<!doctype html><html lang="en"><meta charset="utf-8"><title>Gandalf sequential B3 N300</title>
<style>body{font:16px system-ui;margin:24px;max-width:1200px}td,th{padding:7px;border:1px solid #ddd;text-align:left}table{border-collapse:collapse}th{background:#ddd;cursor:pointer}tr:nth-child(even){background:#f5f5f5}</style>
<h1>Gandalf · Sequential B3 N300</h1><p>2,400 games. No swap passed the acceptance rule (at least +2 pp and a positive approximate 95% paired interval). The confirmed list stays unchanged.</p>
<p>Fresh validation of the strongest inconclusive candidate, Inspired Ultimatum for Talisman of Progress: """+f'{c["delta_pp"]:+.2f} pp, 95% interval {c["lo_pp"]:+.2f} to {c["hi_pp"]:+.2f}, {c["n"]} valid pairs.'+"""</p>
<p><a href="cards.csv">All card metrics</a> · <a href="arms.csv">Per-arm card metrics including validation</a> · <a href="summary.json">Summary</a></p>
<h2>Sequential results</h2><table><tr><th>In</th><th>Out</th><th>Delta pp</th><th>95% interval pp</th><th>Pairs</th><th>Decision</th></tr>"""+"".join(steps)+"""</table>
<h2>All cards</h2><p>Screening observations across six arms. The same seeds recur across arms, so pooled observations are dependent. Intervals in the CSV are nominal Wilson intervals. Validation is separate in arms.csv. Limits excluded. Drawn includes natural and fetched access; T4 ends at own turn four. Tutor access not separately measured.</p>
<input placeholder="Filter cards" oninput="document.querySelectorAll('#cards tbody tr').forEach(r=>r.hidden=!r.textContent.toLowerCase().includes(this.value.toLowerCase()))">
<table id="cards"><thead><tr><th>Card</th><th>Origin</th><th>Drawn WR</th><th>Drawn N</th><th>Played WR</th><th>Played N</th><th>T4 WR</th><th>T4 N</th><th>Rank sum</th></tr></thead><tbody>"""+"".join(body)+"""</tbody></table>
<script>document.querySelectorAll('#cards th').forEach((h,i)=>h.onclick=()=>{let b=document.querySelector('#cards tbody'),d=h.dataset.d==='1'?-1:1;h.dataset.d=d;[...b.rows].sort((a,c)=>d*a.cells[i].textContent.localeCompare(c.cells[i].textContent,undefined,{numeric:true})).forEach(r=>b.append(r))})</script></html>"""
    (dst/"report.html").write_text(page)
if __name__=="__main__":main()
